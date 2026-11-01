# settings.py

import pygame
import os
from os import walk
from os.path import join
import random
from random import choice

import ctypes
import ctypes.wintypes
ctypes.windll.shcore.SetProcessDpiAwareness(2)
window_width = ctypes.windll.user32.GetSystemMetrics(0)
window_height = ctypes.windll.user32.GetSystemMetrics(1)

battle_width, battle_height = 1200, 720

os.chdir(os.path.dirname(os.path.abspath(__file__)))
print("Working directory:", os.getcwd())

raw_tile_size = 16 # actual tile size
reference_width = 1536
reference_height = 864
scale = round(min(window_width / reference_width, window_height / reference_height) * 5)
scale = max(2, scale)
tile_size = raw_tile_size * scale
player_scale = round(scale * 0.75)  # player scale proportional to tile scale
interaction_range = 128
volume = 0.3
sound_settings = {'volume': volume}

# colors
pink = (255, 182, 193)
black = (0, 0, 0)
green = (0, 200, 0)
dark_green = (0, 150, 0)
red = (255, 0, 0)
dark_red = (200, 0, 0)
dark_blue = (39,39,87)
white = (255, 255, 255)

# battle colours
colours={
    'black':'#0F0909',
    'red':'#F20A0A',
    'gray':'#969696',
    'white':'#EDEDED',
    'pink':'#FF8080',
    'beige':'#FBF7D3',
    'brown':'#462902',
    'blue':'#3C78D8',
    }

inventory = {
    #consumables for battle
    'items': [{'name': 'Potion', 'quantity': 3}, {'name': 'Ether', 'quantity': 2}],

    #equipment (not available during battle)
    'gear': [{'name': 'Silver Dagger', 'quantity': 1}],
}

item_data = {
    # consumables
    'Potion':      {'type': 'item', 'effect': 'heal',    'value': 25,  'description': 'Restores 25 HP.'},
    'Strong Potion': {'type': 'item', 'effect': 'heal',    'value': 100, 'description': 'Fully restores HP.'},
    'Phoenix Plume':      {'type': 'item', 'effect': 'revival', 'value': 50,  'description': 'Revives a fallen party member with 50 HP.'},
    'Ether':       {'type': 'item', 'effect': 'mana',    'value': 15,  'description': 'Restores 15 MP.'},

    # gear
    'Silver Dagger': {'type': 'gear', 'effect': 'atk', 'value': 5, 'description': 'A small but sharp dagger.'},
    'Scythe': {'type': 'gear', 'effect': 'atk', 'value': 10, 'description': 'A sleek scythe, well used but well loved.'},
    'Durendal': {'type': 'gear', 'effect': 'atk', 'value': 20, 'description': 'A legendary sword, said to be unbreakable.'},
}
enemy_data={
    'Slime':{'element':'water', 'health':80, 'atk': 10, 'skills': ['splash'], 'xp': 30, 'drops': [{'name': 'Potion', 'quantity': 1}]},

    'Ghost':{'element':'normal', 'health':200, 'atk': 15, 'skills': ['scratch'], 'xp': 60, 'drops': [{'name': 'Ether', 'quantity': 1}]},

    'Wyvern':{'element':'fire', 'health':500, 'atk': 30, 'skills': ['scratch', 'spark', 'nuke'], 'xp': 120, 'drops': [{'name': 'Strong Potion', 'quantity': 1}]},

    'Earth Dragon':{'element': 'plant', 'health':800, 'atk': 60, 'skills': ['scratch', 'nuke', 'spiral', "yggdrasil's judgement"], 'xp': 300, 'drops': [{'name': 'Strong Potion', 'quantity': 2}]},

    'Water Dragon':{'element':'water', 'health':1000, 'atk': 80, 'skills': ['splash', 'hydrocannon', 'leviathan strike'], 'xp': 400, 'drops': [{'name': 'Ether', 'quantity': 3}]},

    'Fire Dragon':{'element':'fire', 'health':1200, 'atk': 100, 'skills': ['spark', 'incinerate', 'solar flare', 'phoenix dance'], 'xp': 500, 'drops': [{'name': 'Phoenix Plume', 'quantity': 3}]},

    'Ice Dragon':{'element':'ice', 'health':1500, 'atk': 120, 'skills': ['shards', 'crystallize', 'blizzard', 'permafrost tomb'], 'xp': 600, 'drops': [{'name': 'Durendal', 'quantity': 1}]},

    'King Dragon':{'element':'fire', 'health':3000, 'atk': 100, 'skills': ['explosion', 'spark', 'nuke', 'phoenix dance'], 'xp': 720, 'drops': [{'name': 'Strong Potion', 'quantity': 1}]},
    }

party_data = {
    'mizu': {'element': 'water', 'health': 100, 'mana': 20, 'atk': 999, 'spd': 25, 'skills': ['splash', 'drown', 'hydrocannon', 'leviathan strike']},
    'aurelia': {'element': 'ice', 'health': 120, 'mana': 25, 'atk': 10, 'spd': 20, 'skills': ['shards', 'crystallize', 'blizzard', 'permafrost tomb']},
    'kai': {'element': 'fire', 'health': 100, 'mana': 20, 'atk': 20, 'spd': 18, 'skills': ['spark', 'incinerate', 'solar flare', 'phoenix dance']},
    'qiqi': {'element': 'plant', 'health': 90, 'mana': 15, 'atk': 20, 'spd': 17, 'skills': ['spiral', 'trap', 'vinewhip', "yggdrasil's judgement"]},
    }
party_xp = {'mizu': 0, 'aurelia': 0, 'kai': 0, 'qiqi': 0}  # xp earned so far, kept between battles
active_party = ['mizu']  # who is in the party right now, Aurelia is added when her dialogue ends
crit_chance = 0.1  # the chance that any attack, from the party or the enemy, is a critical hit
crit_multiplier = 2  # a critical hit deals this many times the normal damage

abilities_data={
    'scratch'               :{'damage':25, 'cost':3, 'element':'normal', 'animation':'scratch', 'level_required': 1},
    'explosion'             :{'damage':80, 'cost':15, 'element':'fire', 'animation':'explosion', 'level_required': 7},
    'nuke'                  :{'damage':90, 'cost':15, 'element':'fire', 'animation':'explosion', 'level_required': 10},

    'spark'                 :{'damage':30, 'cost':5, 'element':'fire', 'animation':'fire', 'level_required': 1},
    'incinerate'            :{'damage':50, 'cost':10, 'element':'fire', 'animation':'fire', 'level_required': 3},
    'solar flare'           :{'damage':80, 'cost':15, 'element':'fire', 'animation':'fire', 'level_required': 5},
    'phoenix dance'         :{'damage':50, 'cost':20, 'element':'special', 'animation':'fire', 'level_required': 10},

    'splash'                :{'damage':30, 'cost':5, 'element':'water', 'animation':'splash', 'level_required': 1},
    'drown'                 :{'damage':50, 'cost':10, 'element':'water', 'animation':'splash', 'level_required': 3},   
    'hydrocannon'           :{'damage':80, 'cost':15, 'element':'water', 'animation':'splash', 'level_required': 5},
    'leviathan strike'      :{'damage':50, 'cost':20, 'element':'special', 'animation':'splash', 'level_required': 10},

    'shards'                :{'damage':30, 'cost':5, 'element':'ice', 'animation':'ice', 'level_required': 1},
    'crystallize'           :{'damage':50, 'cost':10, 'element':'ice', 'animation':'ice', 'level_required': 3},
    'blizzard'              :{'damage':80, 'cost':15, 'element':'ice', 'animation':'ice', 'level_required': 5},
    'permafrost tomb'       :{'damage':50, 'cost':20, 'element':'special', 'animation':'ice', 'level_required': 10},

    'spiral'                :{'damage':30, 'cost':5, 'element':'plant', 'animation':'green', 'level_required': 1},
    'trap'                  :{'damage':50, 'cost':10, 'element':'plant', 'animation':'green', 'level_required': 3},
    'vinewhip'              :{'damage':80, 'cost':15, 'element':'plant', 'animation':'green', 'level_required': 5},
    "yggdrasil's judgement" :{'damage':50, 'cost':20, 'element':'special', 'animation':'green', 'level_required': 10}
    }

element_data={
    'fire':    {'water':0.5, 'ice':1, 'plant':2, 'fire':1, 'normal':1.2, 'special':0.5},
    'water':   {'water':0.5, 'ice':1, 'plant':0.5, 'fire':2, 'normal':1, 'special':0.5},
    'ice':     {'water':2, 'ice':1, 'plant':1, 'fire':1, 'normal':1, 'special':0.5},
    'plant':   {'water':2, 'ice':1, 'plant':1, 'fire':0.5, 'normal':1, 'special':0.5},

    'normal':  {'water':1, 'ice':1, 'plant':1, 'fire':1, 'normal':1, 'special':0.5},
    # can add more :), but must add them to each element data as it would otherwise cause a key error
    'special': {'water':3, 'ice':1, 'plant':3, 'fire':3, 'normal':3, 'special':1},

    }


# levels
max_level = 10
xp_scale = 25  # total xp needed to reach a level is xp_scale * (level - 1) ** 2

growth_data = {
    # stats gained at every level, on top of the starting stats in party_data
    'mizu':    {'health': 12, 'mana': 4, 'atk': 2, 'spd': 2},
    'aurelia': {'health': 14, 'mana': 6, 'atk': 1, 'spd': 1},
    'kai':     {'health': 12, 'mana': 4, 'atk': 3, 'spd': 5},
    'qiqi':    {'health': 10, 'mana': 3, 'atk': 3, 'spd': 4},
    }

def xp_for_level(level):
    return xp_scale * (level - 1) ** 2

def get_level(xp):
    level = 1
    while level < max_level and xp >= xp_for_level(level + 1):
        level += 1
    return level


difficulty_settings = {'level': 'Normal'}  # chosen on the difficulty screen when a new game starts: Easy, Normal or Hard
difficulty_options = ['Easy', 'Normal', 'Hard']