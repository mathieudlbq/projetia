#! /bin/python
# gvim: set fileencoding=utf-8

from typing import Optional, Tuple, Dict, List
import random
import concurrent.futures
import os

from model.region import Unit
from model.territory import Territory
from model.army import Army
from model.state import State
from model.state_informations import territory_occupant, territory_units, reinforcement_units, territories_occupied_by_army, winning_army, game_over, is_defeated_army
from strategy.strategy import Strategy
from strategy.state_actions import do_reinforce, do_bury, do_invade, do_maneuver
from game.game import game, fight_random_outcome
from ais.randoms import strategy_fully_random
from ais.probabilist import strategy_probabilist
from strategy.reinforcements import random_reinforcement
from strategy.maneuvers import random_maneuver

# --- Global Cache & Executor ---
TRANSPOSITION_TABLE = {}
EXECUTOR = None

def get_executor():
    global EXECUTOR
    if EXECUTOR is None:
        # Use fewer workers than CPUs to leave room for the main process and OS
        max_workers = max(1, (os.cpu_count() or 1) - 1)
        EXECUTOR = concurrent.futures.ProcessPoolExecutor(max_workers=max_workers)
    return EXECUTOR

def get_state_hash(s: State) -> int:
    """
    Computes a hash for the state based on territory owners and unit counts.
    """
    # s.state is Dict[Territory, Tuple[Army, int]]
    # We sort items to ensure deterministic order
    items = []
    for t, (army, units) in s.state.items():
        # We use colours for stability across processes if needed, 
        # though here we are hashing within one process usually.
        # For caching, we need value equality.
        items.append((t.name, army.colour, units))
    return hash(tuple(sorted(items)))

def simulate_game_worker(args) -> Optional[str]:
    """
    Worker function for parallel simulation.
    Args: (s, max_depth, start_army_colour)
    Returns: Colour of winning army or None
    """
    s, max_depth, start_army_colour = args
    
    # Reconstruct start_army object from colour
    # We assume s.world.armies is populated
    start_army = next((a for a in s.world.armies if a.colour == start_army_colour), None)
    if not start_army:
        return None

    current_s = s
    armies = sorted(list(s.world.armies), key=lambda x: x.colour)
    
    try:
        start_idx = armies.index(start_army)
    except ValueError:
        start_idx = 0

    n_armies = len(armies)
    
    # Optimization: Pre-fetch strategies to avoid lookups? 
    # Actually, we just use strategy_probabilist directly for everyone to simulate "realistic" play.
    
    for turn in range(max_depth * n_armies):
        current_idx = (start_idx + turn) % n_armies
        a = armies[current_idx]
        
        if is_defeated_army(current_s, a):
            continue
            
        if game_over(current_s):
            return winning_army(current_s).colour

        # --- Turn Logic (Simplified & Realistic) ---
        
        # 1. Reinforce
        # Use strategy_probabilist directly
        R = strategy_probabilist.reinforce(current_s, a)
        current_s = do_reinforce(current_s, R)
        
        # 2. Attack
        while True:
            k = strategy_probabilist.attack(current_s, a)
            if k is None:
                break
                
            (t_a, t_d, n_a) = k
            defender = territory_occupant(current_s, t_d)
            
            # Defender reacts (Probabilist)
            n_d = strategy_probabilist.defend(current_s, t_a, t_d, n_a)
            
            (p_a, p_d) = fight_random_outcome(n_a, n_d)
            
            if p_d == territory_units(current_s, t_d):
                # Conquered
                n_i = strategy_probabilist.invade(current_s, t_a, t_d, n_a, p_a)
                current_s = do_invade(current_s, t_a, t_d, n_a, p_a, n_i)
                
                if game_over(current_s):
                    return winning_army(current_s).colour
            else:
                current_s = do_bury(current_s, t_a, t_d, p_a, p_d)

        # 3. Maneuver
        m = strategy_probabilist.maneuver(current_s, a)
        if m:
            current_s = do_maneuver(current_s, *m)
            
    # Max depth reached
    if game_over(current_s):
         return winning_army(current_s).colour
    return None


class MonteCarloAI:
    """
    Helper class to make strategy methods picklable.
    """
    def __init__(self, n_simulations: int, max_depth: int):
        self.n_simulations = n_simulations
        self.max_depth = max_depth

    def simulate_for_target(self, s: State, start_army: Army, target_army: Army) -> float:
        """
        Runs simulations starting from start_army, returns win rate for target_army.
        Uses Parallelization and Caching.
        """
        # 1. Check Cache
        state_hash = get_state_hash(s)
        cache_key = (state_hash, start_army.colour, target_army.colour)
        
        if cache_key in TRANSPOSITION_TABLE:
            return TRANSPOSITION_TABLE[cache_key]

        # 2. Prepare Tasks
        # We pickle the state s. If s is huge, this is slow. But Risk states are small.
        tasks = [(s, self.max_depth, start_army.colour) for _ in range(self.n_simulations)]
        
        wins = 0
        executor = get_executor()
        
        # 3. Run Parallel Simulations
        try:
            results = list(executor.map(simulate_game_worker, tasks))
            for winner_colour in results:
                if winner_colour == target_army.colour:
                    wins += 1
        except Exception as e:
            print(f"Simulation Error: {e}")
            # Fallback to 0 wins or handle gracefully
            pass

        win_rate = wins / self.n_simulations
        
        # 4. Update Cache
        TRANSPOSITION_TABLE[cache_key] = win_rate
        
        return win_rate

    def heuristic_bonus(self, s: State, a: Army) -> float:
        """
        Simple heuristic to evaluate state quality.
        """
        my_territories = territories_occupied_by_army(s, a)
        n_terr = len(my_territories)
        n_units = sum(territory_units(s, t) for t in my_territories)
        return (n_terr * 1.0 + n_units * 0.5) / 100.0

    def reinforce(self, s: State, a: Army) -> Dict[Territory, Unit]:
        """
        Monte Carlo Reinforcement.
        """
        candidates = []
        candidates.append(strategy_probabilist.reinforce(s, a))
        for _ in range(max(1, self.n_simulations // 5)): # Reduced candidates to save time
             candidates.append(random_reinforcement(s, a))
        
        best_reinforcement = candidates[0]
        best_score = -float('inf')

        for R in candidates:
            next_s = do_reinforce(s, R)
            mc_score = self.simulate_for_target(next_s, a, a)
            h_score = self.heuristic_bonus(next_s, a)
            total_score = 0.8 * mc_score + 0.2 * h_score
            
            if total_score > best_score:
                best_score = total_score
                best_reinforcement = R
        
        return best_reinforcement

    def attack(self, s: State, a: Army) -> Optional[Tuple[Territory, Territory, Unit]]:
        """
        Monte Carlo Attack.
        """
        possible_moves = []
        possible_moves.append(None)
        
        for (t1, t2) in s.world.adjacencies:
            if territory_occupant(s, t1) == a and territory_occupant(s, t2) != a:
                if territory_units(s, t1) > 1:
                    n_max = min(3, territory_units(s, t1) - 1)
                    possible_moves.append((t1, t2, n_max))
        
        if len(possible_moves) == 1:
            return None
            
        best_move = None
        best_score = -float('inf')
        
        for move in possible_moves:
            score = 0.0
            heuristic_val = 0.0
            
            if move is None:
                m = strategy_probabilist.maneuver(s, a)
                next_s = s
                if m:
                    next_s = do_maneuver(s, *m)
                
                armies_list = sorted(list(s.world.armies), key=lambda x: x.colour)
                current_idx = armies_list.index(a)
                next_idx = (current_idx + 1) % len(armies_list)
                next_army = armies_list[next_idx]
                
                mc_val = self.simulate_for_target(next_s, next_army, a)
                
            else:
                (t_a, t_d, n_a) = move
                
                units_att = territory_units(s, t_a)
                units_def = territory_units(s, t_d)
                if units_att >= units_def + 2:
                    heuristic_val += 0.2
                
                # Reduced sampling for attack decision to speed up, 
                # relying on the deep parallel simulation for accuracy
                N_DICE_SAMPLES = 3 
                current_move_mc_sum = 0
                
                for _ in range(N_DICE_SAMPLES):
                    defender = territory_occupant(s, t_d)
                    n_d = strategy_probabilist.defend(s, t_a, t_d, n_a)
                    (p_a, p_d) = fight_random_outcome(n_a, n_d)
                    
                    if p_d == territory_units(s, t_d):
                        n_i = strategy_probabilist.invade(s, t_a, t_d, n_a, p_a)
                        next_s = do_invade(s, t_a, t_d, n_a, p_a, n_i)
                        current_move_mc_sum += self.simulate_for_target(next_s, a, a)
                    else:
                        next_s = do_bury(s, t_a, t_d, p_a, p_d)
                        current_move_mc_sum += self.simulate_for_target(next_s, a, a)
                
                mc_val = current_move_mc_sum / N_DICE_SAMPLES

            total_score = 0.8 * mc_val + 0.2 * heuristic_val
            
            if total_score > best_score:
                best_score = total_score
                best_move = move
                
        return best_move

    def defend(self, s: State, t_a: Territory, t_d: Territory, n: Unit) -> Unit:
        """
        Monte Carlo Defense.
        """
        available = territory_units(s, t_d)
        options = [1]
        if available >= 2:
            options.append(2)
            
        best_option = 1
        best_score = -float('inf')
        
        for n_d in options:
            defender_army = territory_occupant(s, t_d)
            
            N_DICE_SAMPLES = 5
            current_option_score = 0
            
            for _ in range(N_DICE_SAMPLES):
                (p_a, p_d) = fight_random_outcome(n, n_d)
                
                if p_d == territory_units(s, t_d):
                    n_i = strategy_probabilist.invade(s, t_a, t_d, n, p_a)
                    next_s = do_invade(s, t_a, t_d, n, p_a, n_i)
                    attacker_army = territory_occupant(s, t_a)
                    current_option_score += self.simulate_for_target(next_s, attacker_army, defender_army)
                else:
                    next_s = do_bury(s, t_a, t_d, p_a, p_d)
                    attacker_army = territory_occupant(s, t_a)
                    current_option_score += self.simulate_for_target(next_s, attacker_army, defender_army)
            
            score = current_option_score / N_DICE_SAMPLES
            if score > best_score:
                best_score = score
                best_option = n_d
                
        return best_option

    def invade(self, s: State, t_a: Territory, t_d: Territory, n_a: Unit, p_a: Unit) -> Unit:
        """
        Monte Carlo Invasion.
        """
        min_move = n_a - p_a
        max_move = territory_units(s, t_a) - p_a - 1
        
        options = sorted(list(set([min_move, max_move, (min_move + max_move) // 2])))
        
        best_option = min_move
        best_score = -float('inf')
        
        attacker_army = territory_occupant(s, t_a)
        
        for n_i in options:
            next_s = do_invade(s, t_a, t_d, n_a, p_a, n_i)
            score = self.simulate_for_target(next_s, attacker_army, attacker_army)
            
            if score > best_score:
                best_score = score
                best_option = n_i
                
        return best_option

    def maneuver(self, s: State, a: Army) -> Optional[Tuple[Territory, Territory, Unit]]:
        """
        Monte Carlo Maneuver.
        """
        candidates = [None]
        prob_maneuver = strategy_probabilist.maneuver(s, a)
        if prob_maneuver:
            candidates.append(prob_maneuver)
            
        for _ in range(min(3, self.n_simulations // 5)):
            m = random_maneuver(s, a)
            if m not in candidates:
                candidates.append(m)
                
        best_maneuver = None
        best_score = -float('inf')
        
        armies_list = sorted(list(s.world.armies), key=lambda x: x.colour)
        current_idx = armies_list.index(a)
        next_idx = (current_idx + 1) % len(armies_list)
        next_army = armies_list[next_idx]

        for m in candidates:
            next_s = s
            if m:
                next_s = do_maneuver(s, *m)
            
            score = self.simulate_for_target(next_s, next_army, a)
            
            if score > best_score:
                best_score = score
                best_maneuver = m
                
        return best_maneuver


def make_montecarlo_plus_strategy(name: str, n_simulations: int = 30, max_depth: int = 80) -> Strategy:
    """
    Factory function to create an improved Monte Carlo strategy.
    """
    ai = MonteCarloAI(n_simulations, max_depth)
    
    return Strategy(name,
                    ai.reinforce,
                    ai.attack,
                    ai.defend,
                    ai.invade,
                    ai.maneuver)

# Legacy/Default
strategy_monte_carlo = make_montecarlo_plus_strategy("Monte Carlo", n_simulations=5, max_depth=5)
