#! /bin/python
# gvim: set fileencoding=utf-8
#
# (c) November 14, 2025, Mondestin Pounga, Polytech Nantes, University of Nantes
#
# Licence:  proprietary
# The use of this library is not authorised outside the Polytechnic School of the University of Nantes.
#

__all__ = [
    'strategy_probabilist'
]

from strategy.strategy import Strategy
from strategy.reinforcements import random_reinforcement, random_uniform_reinforcement, frontier_reinforcement, regional_reinforcement, anti_weakest_reinforcement, probabilist_reinforcement
from strategy.attacks import aggressive_reactive_attack, careful_reactive_attack, random_attack, probabilist_attack, regional_attack, anti_weakest_attack
from strategy.defenses import random_defense, maximum_defense, probabilist_defense
from strategy.invasions import random_uniform_invasion, uniform_invasion, minimal_invasion
from strategy.maneuvers import random_maneuver, random_uniform_maneuver, frontier_maneuver

strategy_probabilist = Strategy("Probabilist",
                                probabilist_reinforcement,
                                probabilist_attack,
                                probabilist_defense,
                                uniform_invasion,
                                frontier_maneuver)