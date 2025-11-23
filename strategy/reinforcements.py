#! /bin/python
# gvim: set fileencoding=utf-8
#
# (c) September 1, 2025, José Martinez, Polytech Nantes, University of Nantes
#
# Licence:  proprietary
# The use of this library is not authorised outside the Polytechnic School of the University of Nantes.
#


"""
Several strategies are provided in order to reinforce an army.

Notice that the pre- and post-conditions of these functions would not need to be tested.
They are already ensured by the strategies.
However, they are repeated to the programmer for clarity and documentation.
Also, this allows to detect a possible flaw closer to its source.
A model is given below.
Notice that post-conditions can be strengthen.

def model_of_reinforcement_function (s: State,
                                     a: Army) -> Dict[Territory, Unit]:
    '''
    :parameter s:  a current state
    :parameter a:  an army to reinforce

    :pre:  The army belongs to the state
    :pre:  The army must not be defeated
    :pre:  The reinforcement units has to be strictly positive (normally, redundant with the previous one)

    :post:  The selected territories belong to the army
    :post:  Each selected territory must receive at least one unit
    :post:  The sum of all the reinforcement units must be equal to `reinforcement_units(s, a)`
    '''
    # PRE-CONDITION
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "unknown army to reinforce"
    assert not is_defeated_army(s, a), "defeated army cannot be reinforced"
    assert reinforcement_units(s, a) > 0, "reinforcements units have to be strictly positive"

    result = DO_SOME_STUFF

    # POST-CONDITION
    assert all(result[t].army == a for t in result), "The selected territories belong to the army"
    assert all(result[t] > 0 for t in result), "Each selected territory must receive at least one unit"
    assert sum(result[t] for t in result) == reinforcement_units(s, a), "The sum of all the reinforcement units must be equal to {reinforcement_units(s, a)}"

    return result
"""


__all__ = [
    'random_reinforcement',
    'random_uniform_reinforcement',
    'probabilist_reinforcement'
    ]


from typing import Dict
from random import shuffle, randint, sample, choice
from model.region import Unit
from model.territory import Territory
from model.state import State
from model.army import Army
from model.state_informations import is_defeated_army, territories_occupied_by_army, reinforcement_units, bordering_territories, territory_occupant, territory_units, army_units
from random import choices
from probabilities_single_battle import (
    all_battles_11, all_battles_12, all_battles_21, all_battles_22,
    all_battles_31, all_battles_32
)

def one_round_def_loses_probability():
    table = {}

    def loss_prob(dist):
        return sum(dist[(pa, pd)] for (pa, pd) in dist if pd > 0)

    table[(1,1)] = loss_prob(all_battles_11())
    table[(1,2)] = loss_prob(all_battles_12())
    table[(2,1)] = loss_prob(all_battles_21())
    table[(2,2)] = loss_prob(all_battles_22())
    table[(3,1)] = loss_prob(all_battles_31())
    table[(3,2)] = loss_prob(all_battles_32())

    return table

BATTLE_PROB = one_round_def_loses_probability()



def random_reinforcement (s: State,
                          a: Army) -> Dict[Territory, Unit]:
    """
    A random sub-set of the territories receives a random number of units.
    """
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "unknown army to reinforce"
    assert not is_defeated_army(s, a), "defeated army cannot be reinforced"
    assert reinforcement_units(s, a) > 0, "reinforcements units have to be strictly positive"

    T_a = territories_occupied_by_army(s, a)
    card_T_a = len(T_a)
    k = randint(1, min(reinforcement_units(s, a), card_T_a)) # type: Unit
    (q, r) = divmod(reinforcement_units(s, a), k)
    result = { t: q
               for t in sample(list(T_a), k) }
    for _ in range(r):
        result[choice(list(result))] += 1

    assert all(territory_occupant(s, t) == a for t in result), "The selected territories belong to the army"
    assert all(result[t] > 0 for t in result), "Each selected territory must receive at least one unit"
    assert sum(result[t] for t in result) == reinforcement_units(s, a), "The sum of all the reinforcement units must be equal to {reinforcement_units(s, a)}"

    return result


def random_uniform_reinforcement (s: State,
                                  a: Army) -> Dict[Territory, Unit]:
    """
    The new units are as evenly as possible distributed over the territories, plus a random distribution of bonuses.

    :post:  uniform distribution of the units
    """
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "unknown army to reinforce"
    assert not is_defeated_army(s, a), "defeated army cannot be reinforced"
    assert reinforcement_units(s, a) > 0, "reinforcements units have to be strictly positive"

    u_a = reinforcement_units(s, a)
    T_a = list(territories_occupied_by_army(s, a))
    shuffle(T_a)
    N_a = [ n_a
            for i in range(len(T_a))
            if (n_a := u_a // len(T_a) + (1 if i < u_a % len(T_a) else 0)) > 0 ]
    result = dict(zip(T_a, N_a))

    assert all(territory_occupant(s, t) == a for t in result), "The selected territories belong to the army"
    assert all(result[t] > 0 for t in result), "Each selected territory must receive at least one unit"
    assert sum(result[t] for t in result) == reinforcement_units(s, a), "The sum of all the reinforcement units must be equal to {reinforcement_units(s, a)}"
    assert all(abs(result[t_0] - result[t_1]) <= 1 for t_0 in result for t_1 in result), "uniform distribution of the units"

    return result


def frontier_reinforcement(s: State, a: Army) -> Dict[Territory, Unit]:
    """
    Places all reinforcement units on a single territory: the one bordering the 
    weakest adjacent enemy territory.
    """
    # PRE-CONDITION
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "unknown army to reinforce"
    assert not is_defeated_army(s, a), "defeated army cannot be reinforced"
    assert reinforcement_units(s, a) > 0, "reinforcements units have to be strictly positive"

    n = reinforcement_units(s, a)
    possible_targets = []
    my_territories = list(territories_occupied_by_army(s, a))

    # We are guaranteed by pre-conditions that my_territories is not empty.

    for t_a in my_territories:
        # Check all neighbors of our territory
        for t_d in bordering_territories(s, t_a):
            # If the neighbor is an enemy
            if territory_occupant(s, t_d) != a:
                # Store (enemy_units, defending_territory, our_attacking_territory)
                possible_targets.append((territory_units(s, t_d), t_d, t_a))
    
    if not possible_targets:
        # No adjacent enemies, just place all units on the first territory
        # We know my_territories[0] exists due to pre-conditions
        result = {my_territories[0]: n}
    else:
        # Sort targets:
        # 1. Find the weakest enemy (min enemy_units)
        # 2. (Tie-breaker) Reinforce our *strongest* territory that can attack it
        possible_targets.sort(key=lambda x: (x[0], -territory_units(s, x[2])))
        
        # Get the best territory to attack from
        best_t_a = possible_targets[0][2]
        result = {best_t_a: n}

    # POST-CONDITION
    assert all(territory_occupant(s, t) == a for t in result), "The selected territories belong to the army"
    assert all(result[t] > 0 for t in result), "Each selected territory must receive at least one unit"
    assert sum(result[t] for t in result) == reinforcement_units(s, a), f"The sum of all the reinforcement units must be equal to {reinforcement_units(s, a)}"

    return result


def regional_reinforcement(s: State, a: Army) -> Dict[Territory, Unit]:
    """
    Places all reinforcement units on a single territory: the one best 
    positioned to attack and complete a region.
    """
    # PRE-CONDITION
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "unknown army to reinforce"
    assert not is_defeated_army(s, a), "defeated army cannot be reinforced"
    assert reinforcement_units(s, a) > 0, "reinforcements units have to be strictly positive"

    n = reinforcement_units(s, a)
    possible_targets = []
    my_territories = list(territories_occupied_by_army(s, a))

    # We are guaranteed by pre-conditions that my_territories is not empty.

    for t_a in my_territories:
        for t_d in bordering_territories(s, t_a):
            # If the neighbor is an enemy
            if territory_occupant(s, t_d) != a:
                # --- Region Logic ---
                # Find the region of the enemy territory
                r_d = s.world.region(t_d)
                # Count how many territories in that region are *not* ours
                unowned_in_region = sum(1 for t in r_d.territories if territory_occupant(s, t) != a)
                # --- Standard Logic ---
                enemy_units = territory_units(s, t_d)
                
                # Store (priority_score, secondary_score, territory_to_reinforce)
                possible_targets.append((unowned_in_region, enemy_units, t_a))
    
    if not possible_targets:
        # No adjacent enemies, just place all units on the first territory
        result = {my_territories[0]: n}
    else:
        # Sort targets:
        # 1. (min) Territories in regions we almost own (unowned_in_region = 1 is best)
        # 2. (min) Weakest enemy (enemy_units)
        possible_targets.sort(key=lambda x: (x[0], x[1]))
        
        # Get the best territory to attack from
        best_t_a = possible_targets[0][2]
        result = {best_t_a: n}

    # POST-CONDITION
    assert all(territory_occupant(s, t) == a for t in result), "The selected territories belong to the army"
    assert all(result[t] > 0 for t in result), "Each selected territory must receive at least one unit"
    assert sum(result[t] for t in result) == reinforcement_units(s, a), f"The sum of all the reinforcement units must be equal to {reinforcement_units(s, a)}"

    return result

    

def anti_weakest_reinforcement(s: State, a: Army) -> Dict[Territory, Unit]:
    """
    Finds the weakest opponent (by total units) and places all reinforcements
    on the player's strongest territory adjacent to that opponent.
    """
    # PRE-CONDITION
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "unknown army to reinforce"
    assert not is_defeated_army(s, a), "defeated army cannot be reinforced"
    assert reinforcement_units(s, a) > 0, "reinforcements units have to be strictly positive"

    n = reinforcement_units(s, a)
    my_territories = list(territories_occupied_by_army(s, a))
    
    # 1. Find the weakest opponent
    opponents = [army for army in s.world.armies if army != a and not is_defeated_army(s, army)]
    if not opponents:
        # No opponents left, just reinforce first territory
        return {my_territories[0]: n} 

    # Find weakest by total units (needs `army_units` in file imports)
    weakest_opponent = min(opponents, key=lambda opp: army_units(s, opp))
    
    # 2. Find our territories adjacent to the weakest
    our_frontier_to_weakest = []
    for t_a in my_territories:
        is_border = False
        for t_d in bordering_territories(s, t_a):
            if territory_occupant(s, t_d) == weakest_opponent:
                is_border = True
                break
        if is_border:
            our_frontier_to_weakest.append(t_a)
                
    if not our_frontier_to_weakest:
        # We have no territories bordering the weakest.
        # Fallback: reinforce our strongest territory, maybe to attack someone else
        best_t_a = max(my_territories, key=lambda t: territory_units(s, t))
        result = {best_t_a: n}
    else:
        # 3. Reinforce our *strongest* territory on that front
        best_t_a = max(our_frontier_to_weakest, key=lambda t: territory_units(s, t))
        result = {best_t_a: n}

    # POST-CONDITION
    assert all(territory_occupant(s, t) == a for t in result), "The selected territories belong to the army"
    assert all(result[t] > 0 for t in result), "Each selected territory must receive at least one unit"
    assert sum(result[t] for t in result) == reinforcement_units(s, a), f"The sum of all the reinforcement units must be equal to {reinforcement_units(s, a)}"

    return result


def probabilist_reinforcement(s: State, a: Army) -> Dict[Territory, Unit]: 
    """
    Distribute reinforcements to territories of army `a` giving priority
    to territories that have the highest risk of being conquered by neighbours.
    Returns a dict {territory: units_to_add}.
    """
    # PRE-CONDITION
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "unknown army to reinforce"
    assert not is_defeated_army(s, a), "defeated army cannot be reinforced"

    n_total = reinforcement_units(s, a)
    assert n_total > 0, "reinforcements must be strictly positive"

    T_a = list(territories_occupied_by_army(s, a))

    risks = {}

    for t in T_a:
        def_units = min(2, territory_units(s, t))
        if def_units <= 0:
            risks[t] = 0.0
            continue

        p_survive = 1.0
        for n in s.world.territories:
            if (t, n) in s.world.adjacencies and territory_occupant(s, n) != a:
                atk_units = territory_units(s, n)
                if atk_units > 1:
                    dice_att = min(3, atk_units - 1)
                    dice_def = def_units
                    p = BATTLE_PROB[(dice_att, dice_def)]
                    p_survive *= (1 - p)

        risks[t] = 1 - p_survive

    if sum(risks.values()) == 0:
        weights = {t: 1 for t in T_a}
    else:
        weights = risks

    allocation = {t: 0 for t in T_a}

    Ts = list(T_a)
    Ws = [weights[t] for t in Ts]

    for _ in range(n_total):
        t_chosen = choices(Ts, weights=Ws)[0]
        allocation[t_chosen] += 1

    result = {t: allocation[t] for t in allocation if allocation[t] > 0}

    if len(result) == 0:
        t_max = max(T_a, key=lambda t: risks[t])
        result = {t_max: n_total}

    # POST-CONDITION
    assert all(territory_occupant(s, t) == a for t in result), "The selected territories belong to the army"
    assert all(result[t] > 0 for t in result), "Each selected territory must receive at least one unit"
    assert sum(result[t] for t in result) == reinforcement_units(s, a), f"The sum of all the reinforcement units must be equal to {reinforcement_units(s, a)}"


    return result