#! /bin/python
# gvim: set fileencoding=utf-8
#
# (c) September 8, 2025, José Martinez, Polytech Nantes, University of Nantes
#
# Licence:  proprietary
# The use of this library is not authorised outside the Polytechnic School of the University of Nantes.
#


"""
Several strategies are provided in order to attack an opponent army.

Notice that the pre- and post-conditions of these functions would not need to be tested.
They are already ensured by the strategies.
However, they are repeated to the programmer for clarity and documentation.
Also, this allows to detect a possible flaw closer to its source.
A model is given below.
Notice that post-conditions can be strengthen.

def model_of_attack_function (s: State,
                              a: Army) -> Optional[Tuple[Territory, Territory, Unit]]:
    '''
    :parameter s:  a current state
    :parameter a:  an army to reinforce

    :pre:  The army must belong to the current state
    :pre:  The army must not be defeated

    :post:  The attacking territory belongs to the current state
    :post:  The defending territory belongs to the current state
    :post:  The attacking territory is occupied by the army
    :post:  The defending territory is not occupied by the army
    :post:  The attacking units is between one and three
    :post:  The attacking units is strictly less than the number of available units
    '''
    # PRE-CONDITION
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "The army must belong to the current state"
    assert not is_defeated_army(s, a), "The army must not be defeated"

    result = DO_SOME_STUFF

    # POST-CONDITION
    if result is not None:
        (t_a, t_d, n) = result
        assert isinstance(t_a, Territory)
        assert isinstance(t_d, Territory)
        assert t_a in s.state, "The attacking territory belongs to the current state"
        assert t_d in s.state, "The defending territory belongs to the current state"
        assert territory_occupant(s, t_a) == a, "The attacking territory is occupied by the army"
        assert territory_occupant(s, t_d) != a, "The defending territory is not occupied by the army"
        assert n in { 1, 2, 3 }, "The attacking units is between one and three"
        assert n < territory_units(s, t_a), "The attacking units is strictly less than the number of available units"

    return result
"""


__all__ = [
    'random_attack',
    'reactive_attack'
    ]


from typing import Tuple, Optional
from random import choice
from model.region import Unit
from model.army import Army
from model.territory import Territory
from model.state import State
from model.state_informations import territory_occupant, territory_units, is_defeated_army, bordering_territories, army_units


def random_attack (s: State,
                   a: Army) -> Optional[Tuple[Territory, Territory, Unit]]:
    """
    A totally random attack between any two bordering and enemy territories with any number of units.
    """
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "the army must belong to the current state"
    assert not is_defeated_army(s, a), "The army must not be defeated"

    A = [ (t_a, t_d, n)
          for (t_a, t_d) in s.world.adjacencies
          if territory_occupant(s, t_a) == a
          if territory_occupant(s, t_d) != a
          if (u_a := territory_units(s, t_a)) > 1
          for n in range(1, min(3, u_a - 1) + 1) ]
    
    if len(A) == 0:
        result = None
    else:
        result = choice(A)

    if result is not None:
        (t_a, t_d, n) = result
        assert isinstance(t_a, Territory)
        assert isinstance(t_d, Territory)
        assert t_a in s.state, "The attacking territory belongs to the current state"
        assert t_d in s.state, "The defending territory belongs to the current state"
        assert territory_occupant(s, t_a) == a, "The attacking territory is occupied by the army"
        assert territory_occupant(s, t_d) != a, "The defending territory is not occupied by the army"
        assert n in { 1, 2, 3 }, "The attacking units is between one and three"
        assert n < territory_units(s, t_a), "The attacking units is strictly less than the number of available units"

    return result


def aggressive_reactive_attack (s: State,a: Army) -> Optional[Tuple[Territory, Territory, Unit]]:
    """
    Attack between two bordering territories choosing the weakest and attacking with maximum dices
    """ 

    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "the army must belong to the current state"
    assert not is_defeated_army(s, a), "The army must not be defeated"

    A = [ (t_a, t_d, n)
          for (t_a, t_d) in s.world.adjacencies
          if territory_occupant(s, t_a) == a
          if territory_occupant(s, t_d) != a
          if (u_a := territory_units(s, t_a)) > 1
          for n in range(1, min(3, u_a - 1) + 1) ]
    
    if len(A) == 0:
        return None
    else:
        result = min(A, key=lambda attack: 
        (
            territory_units(s, attack[1]),  # Priorité 1: Minimiser les unités du défenseur
            -territory_units(s, attack[0]), # Priorité 2: Maximiser les unités de l'attaquant (astuce: min(-x) = max(x))
            -attack[2]                      # Priorité 3: Maximiser le nombre de dés (même astuce)
        )
    )

    if result is not None:
        (t_a, t_d, n) = result
        assert isinstance(t_a, Territory)
        assert isinstance(t_d, Territory)
        assert t_a in s.state, "The attacking territory belongs to the current state"
        assert t_d in s.state, "The defending territory belongs to the current state"
        assert territory_occupant(s, t_a) == a, "The attacking territory is occupied by the army"
        assert territory_occupant(s, t_d) != a, "The defending territory is not occupied by the army"
        assert n in { 1, 2, 3 }, "The attacking units is between one and three"
        assert n < territory_units(s, t_a), "The attacking units is strictly less than the number of available units"

    return result

def careful_reactive_attack (s: State,a: Army) -> Optional[Tuple[Territory, Territory, Unit]]:
    """
    Attack between two bordering territories choosing the weakest and attacking with minimum dices
    """

    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "the army must belong to the current state"
    assert not is_defeated_army(s, a), "The army must not be defeated"

    A = [ (t_a, t_d, n)
          for (t_a, t_d) in s.world.adjacencies
          if territory_occupant(s, t_a) == a
          if territory_occupant(s, t_d) != a
          if (u_a := territory_units(s, t_a)) > 1
          for n in range(1, min(3, u_a - 1) + 1) ]
    
    if len(A) == 0:
        return None
    else:
        result = max(A, key=lambda attack:
            (
                # Priorité 1: Maximiser la différence de force
                territory_units(s, attack[0]) - territory_units(s, attack[1]),
                # Priorité 2: Minimiser le nombre de dés (astuce: max(-x) = min(x))
                -attack[2]
            )
        )

    if result is not None:
        (t_a, t_d, n) = result
        assert isinstance(t_a, Territory)
        assert isinstance(t_d, Territory)
        assert t_a in s.state, "The attacking territory belongs to the current state"
        assert t_d in s.state, "The defending territory belongs to the current state"
        assert territory_occupant(s, t_a) == a, "The attacking territory is occupied by the army"
        assert territory_occupant(s, t_d) != a, "The defending territory is not occupied by the army"
        assert n in { 1, 2, 3 }, "The attacking units is between one and three"
        assert n < territory_units(s, t_a), "The attacking units is strictly less than the number of available units"

    return result

def probabilist_attack(s: State,
                       a: Army,
                       seuil_proba: float = 0.5) -> Optional[Tuple[Territory, Territory, Unit]]:
    """
    A probabilistic attack that chooses the most favorable (attacker, defender, units)
    combination according to estimated victory probabilities.
    """

    # --- PRECONDITIONS ---
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "the army must belong to the current state"
    assert not is_defeated_army(s, a), "The army must not be defeated"

    # --- TABLE DES PROBABILITÉS ---
    table_proba = {
        (1, 1): 0.42,
        (1, 2): 0.25,
        (2, 1): 0.58,
        (2, 2): 0.39,
        (3, 1): 0.66,
        (3, 2): 0.47,
    }

    # --- GÉNÉRATION DES ATTAQUES POSSIBLES ---
    A = [
        (t_a, t_d, n)
        for (t_a, t_d) in s.world.adjacencies
        if territory_occupant(s, t_a) == a
        if territory_occupant(s, t_d) != a
        if (u_a := territory_units(s, t_a)) > 1
        for n in range(1, min(3, u_a - 1) + 1)
    ]

    if len(A) == 0:
        result = None  # aucune attaque possible
    else:
        # --- ÉVALUATION DES PROBABILITÉS ---
        best_attack = None
        best_proba = 0.0

        for (t_a, t_d, n) in A:
            u_d = territory_units(s, t_d)
            n_def = min(2, u_d)
            p = table_proba.get((n, n_def), 0.0)

            if p > best_proba:
                best_proba = p
                best_attack = (t_a, t_d, n)

        # --- CHOIX FINAL SELON LE SEUIL ---
        result = best_attack if (best_attack and best_proba >= seuil_proba) else None

    # --- POSTCONDITIONS ---
    if result is not None:
        (t_a, t_d, n) = result
        assert isinstance(t_a, Territory)
        assert isinstance(t_d, Territory)
        assert t_a in s.state, "The attacking territory belongs to the current state"
        assert t_d in s.state, "The defending territory belongs to the current state"
        assert territory_occupant(s, t_a) == a, "The attacking territory is occupied by the army"
        assert territory_occupant(s, t_d) != a, "The defending territory is not occupied by the army"
        assert n in {1, 2, 3}, "The attacking units is between one and three"
        assert n < territory_units(s, t_a), "The attacking units is strictly less than the number of available units"

    return result



def regional_attack(s: State, a: Army) -> Optional[Tuple[Territory, Territory, Unit]]:
    """
    Chooses an attack that prioritizes completing a region.
    Failing that, attacks the weakest enemy.
    """
    # PRE-CONDITION
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "the army must belong to the current state"
    assert not is_defeated_army(s, a), "The army must not be defeated"

    # Get all possible attacks (like in random_attack)
    A = [ (t_a, t_d, n)
          for (t_a, t_d) in s.world.adjacencies
          if territory_occupant(s, t_a) == a
          if territory_occupant(s, t_d) != a
          if (u_a := territory_units(s, t_a)) > 1
          for n in range(1, min(3, u_a - 1) + 1) ]
    
    if len(A) == 0:
        result = None
    else:
        # Sort attacks based on a priority list:
        # 1. (min) Unowned territories in target's region (best is 1)
        # 2. (min) Units on target territory (weakest target)
        # 3. (max) Units on our attacking territory (strongest attacker)
        # 4. (max) Number of dice used (max damage)
        result = min(A, key=lambda attack: 
            (
                sum(1 for t in s.world.region(attack[1]).territories if territory_occupant(s, t) != a),
                territory_units(s, attack[1]),
                -territory_units(s, attack[0]),
                -attack[2]
            )
        )

    # POST-CONDITION
    if result is not None:
        (t_a, t_d, n) = result
        assert isinstance(t_a, Territory)
        assert isinstance(t_d, Territory)
        assert t_a in s.state, "The attacking territory belongs to the current state"
        assert t_d in s.state, "The defending territory belongs to the current state"
        assert territory_occupant(s, t_a) == a, "The attacking territory is occupied by the army"
        assert territory_occupant(s, t_d) != a, "The defending territory is not occupied by the army"
        assert n in { 1, 2, 3 }, "The attacking units is between one and three"
        assert n < territory_units(s, t_a), "The attacking units is strictly less than the number of available units"

    return result

    
    
def anti_weakest_attack(s: State, a: Army) -> Optional[Tuple[Territory, Territory, Unit]]:
    """
    Finds the weakest opponent (by total units) and only attacks them.
    Among possible attacks, it chooses their weakest territory.
    """
    # PRE-CONDITION
    assert isinstance(s, State)
    assert isinstance(a, Army)
    assert a in s.world.armies, "the army must belong to the current state"
    assert not is_defeated_army(s, a), "The army must not be defeated"

    # 1. Find the weakest opponent
    opponents = [army for army in s.world.armies if army != a and not is_defeated_army(s, army)]
    if not opponents:
        return None # No one to attack

    # Find weakest by total units (needs `army_units` in file imports)
    weakest_opponent = min(opponents, key=lambda opp: army_units(s, opp))

    # 2. Get all possible attacks *only* against the weakest
    A_weakest = [ (t_a, t_d, n)
                 for (t_a, t_d) in s.world.adjacencies
                 if territory_occupant(s, t_a) == a
                 if territory_occupant(s, t_d) == weakest_opponent # <-- The key change
                 if (u_a := territory_units(s, t_a)) > 1
                 for n in range(1, min(3, u_a - 1) + 1) ]
    
    if len(A_weakest) == 0:
        result = None # No possible attacks against the weakest
    else:
        # 3. Sort attacks (same as aggressive_reactive):
        #    a. (min) Weakest *defending* territory
        #    b. (max) Strongest *attacking* territory
        #    c. (max) Max dice
        result = min(A_weakest, key=lambda attack: 
            (
                territory_units(s, attack[1]),  # Weakest defender
                -territory_units(s, attack[0]), # Strongest attacker
                -attack[2]                      # Max dice
            )
        )

    # POST-CONDITION
    if result is not None:
        (t_a, t_d, n) = result
        assert isinstance(t_a, Territory)
        assert isinstance(t_d, Territory)
        assert t_a in s.state, "The attacking territory belongs to the current state"
        assert t_d in s.state, "The defending territory belongs to the current state"
        assert territory_occupant(s, t_a) == a, "The attacking territory is occupied by the army"
        assert territory_occupant(s, t_d) != a, "The defending territory is not occupied by the army"
        assert n in { 1, 2, 3 }, "The attacking units is between one and three"
        assert n < territory_units(s, t_a), "The attacking units is strictly less than the number of available units"
        assert territory_occupant(s, t_d) == weakest_opponent, "Must be attacking the weakest opponent"

    return result