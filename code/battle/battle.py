# code/battle/battle.py
import pygame
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from settings import *
from battle.support import *
from battle.timer import Timer
from battle.enemy import Player as BattlePlayer, Enemy, Attributes
from battle.ui import UI, OpponentUI
from battle.attack import AttackAnimationSprite
from random import choice, choices, random

battle_assets = {}

def load_battle_assets():
    # loads every battle image and sound once, so starting a battle does not freeze the game
    if not battle_assets:
        battle_assets['back'] = folder_importer('..', 'images', 'back')
        battle_assets['front'] = {name: remove_white_background(surf) for name, surf in folder_importer('..', 'images', 'front').items()}
        battle_assets['other'] = folder_importer('..', 'images', 'other')
        battle_assets['simple'] = folder_importer('..', 'images', 'simple')
        battle_assets['attacks'] = tile_importer(4, '..', 'images', 'attacks')
        audio = audio_importer('..', 'audio', 'bg music')
        audio.update(audio_importer('..', 'audio', 'sfx'))
        audio.update(audio_importer('..', 'audio', 'ui'))
        battle_assets['audio'] = audio
        battle_assets['other']['bg'] = pygame.transform.scale(battle_assets['other']['bg'], (battle_width, battle_height))
    return battle_assets

class Battle:
    def __init__(self, enemy_name, screen, inventory):
        self.screen = screen
        self.canvas = pygame.Surface((battle_width, battle_height))
        self.result = None  # None = ongoing, would be 'win', 'lose', or 'escape'
        self.player_active = True
        self.inventory = inventory

        self.import_assets()
        for sound in self.audio.values():
            sound.set_volume(sound_settings['volume'])
        self.audio['critters1'].play(-1)

        self.all_sprites = pygame.sprite.Group()

        player_list = list(active_party)  # only the characters who have joined the party fight
        self.player_chars = [BattlePlayer(name, self.back_surfs[name]) for name in player_list]
        self.player = self.player_chars[0]
        self.all_sprites.add(*self.player_chars)

        # each party member keeps their own corner of the battle screen, whoever else is in the party
        corners = {
            'mizu': ('bottomleft', (0, battle_height)),
            'aurelia': ('bottomright', (battle_width, battle_height)),
            'kai': ('topleft', (0, 0)),
            'qiqi': ('topright', (battle_width, 0)),
        }
        for char in self.player_chars:
            anchor, position = corners[char.name]
            setattr(char.rect, anchor, position)

        # the battle image is looked up by the enemy's name, in lower case or as written
        enemy_surf = self.front_surfs.get(enemy_name.lower()) or self.front_surfs.get(enemy_name) or self.front_surfs.get('no_image_enemy')
        self.enemy = Enemy(enemy_name, enemy_surf, self.all_sprites)

        # turn order
        self.ui = UI(self.player, self.player_chars, self.simple_surfs, self.get_input, self.inventory)
        self.opponent_ui = OpponentUI(self.enemy)
        self.ui.screen = self.canvas
        self.opponent_ui.screen = self.canvas
        self.ui.to_canvas = self.to_canvas

        # planning and execution
        self.phase = 'planning'    # 'planning' = everyone chooses, 'executing' = the choices play out, 'ending' = the battle is over
        self.planned = {}          # character -> (action type, data)
        self.exec_queue = []       # chosen actions sorted by spd, fastest first
        self.exec_index = 0
        self.next_action_time = 0  # time in ms when the next action may play
        self.narration = ''        # sentence describing the action that is playing

        # ending
        self.outcome = None        # 'win' or 'lose', handed over as self.result once the player presses space
        self.ending_stage = None   # 'hold', 'drain', 'slide' or 'panel'
        self.stage_start = 0
        self.grey_amount = 0       # 0 = full colour, 1 = fully grey
        self.panel_progress = 0    # 0 = panel off the screen, 1 = panel in place
        self.enemy_y = 0
        self.slide_speed = 0
        self.xp_gained = 0
        self.rewards = []
        self.level_ups = {}
        self.critical = False      # True when its a critical hit
        self.big_font = pygame.font.Font(None, 72)
        self.start_planning()

    def start_planning(self):
        self.phase = 'planning'
        self.planned = {}
        self.narration = ''
        self.next_planner()

    def next_planner(self):
        # the first living character without a chosen action gets the menu
        for char in self.player_chars:
            if char.health > 0 and char not in self.planned:
                self.player = char
                self.ui.player = char
                self.ui.state = 'General'
                self.player_active = True
                return
        self.start_execution()

    def start_execution(self):
        self.phase = 'executing'
        self.player_active = False
        # every chosen action plays out in spd order, fastest first
        self.exec_queue = sorted(self.planned.items(), key=lambda pair: pair[0].spd, reverse=True)
        self.exec_index = 0
        self.next_action_time = pygame.time.get_ticks() + 500

    def run_next_action(self):
        delay = 1200
        if self.exec_index < len(self.exec_queue):
            char, (state, data) = self.exec_queue[self.exec_index]
            self.exec_index += 1
            if char.health > 0:
                self.perform_action(char, state, data)
            else:
                delay = 0  # knocked out earlier this round, so their action is skipped
        elif self.exec_index == len(self.exec_queue):
            self.exec_index += 1
            self.enemy_turn()
        else:
            self.start_planning()  # round over, everyone chooses again
            return
        self.check_result()
        self.next_action_time = pygame.time.get_ticks() + delay

    def check_result(self):
        if self.enemy.health <= 0:
            self.begin_ending('win')
        elif not any(p.health > 0 for p in self.player_chars):
            self.begin_ending('lose')

    def begin_ending(self, outcome):
        # self.result is only set once the ending has played and the player has pressed space
        self.audio['critters1'].stop()
        self.phase = 'ending'
        self.outcome = outcome
        self.player_active = False
        if outcome == 'win':
            self.collect_rewards()
        self.set_stage('hold')

    def set_stage(self, stage):
        self.ending_stage = stage
        self.stage_start = pygame.time.get_ticks()

    def collect_rewards(self):
        data = enemy_data[self.enemy.name]
        self.xp_gained = data.get('xp', 0)
        for char in self.player_chars:
            party_xp[char.name] += self.xp_gained
            new_level = get_level(party_xp[char.name])
            if new_level > char.level:
                levels = new_level - char.level
                gains = {stat: growth_data[char.name][stat] * levels for stat in ('health', 'mana', 'atk', 'spd')}
                unlocked = [skill for skill in char.abilities if char.level < abilities_data[skill]['level_required'] <= new_level]
                self.level_ups[char.name] = {'old': char.level, 'new': new_level, 'gains': gains, 'skills': unlocked}
                char.level = new_level
        self.rewards = []
        for drop in data.get('drops', []):
            for item in self.inventory['items']:
                if item['name'] == drop['name']:
                    item['quantity'] += drop['quantity']
                    break
            else:
                self.inventory['items'].append({'name': drop['name'], 'quantity': drop['quantity']})
            self.rewards.append(f"{drop['name']} x{drop['quantity']}")

    def update_ending(self, dt):
        elapsed = pygame.time.get_ticks() - self.stage_start
        if self.ending_stage == 'hold':
            if elapsed >= 600:  # a short pause on the final hit
                self.set_stage('drain')
                self.audio['win' if self.outcome == 'win' else 'fail'].play()
        elif self.ending_stage == 'drain':
            self.grey_amount = min(1, elapsed / 900)  # the colour fades to grey
            if elapsed >= 900:
                self.enemy_y = self.enemy.rect.y
                self.slide_speed = 0
                self.set_stage('slide' if self.outcome == 'win' else 'panel')
        elif self.ending_stage == 'slide':
            # the enemy speeds up as it slides down off the screen
            self.slide_speed += 2000 * dt
            self.enemy_y += self.slide_speed * dt
            self.enemy.rect.y = round(self.enemy_y)
            if self.enemy.rect.top > battle_height:
                self.set_stage('panel')
        elif self.ending_stage == 'panel':
            self.panel_progress = min(1, elapsed / 700)
            if self.panel_progress >= 1 and (pygame.key.get_just_pressed()[pygame.K_SPACE] or pygame.mouse.get_just_pressed()[0]):
                self.result = self.outcome

    def get_input(self, state, data=None):
        if state == 'Switch':
            # free action, only changes who is choosing
            self.player = data
            self.ui.player = self.player
            return

        if state == 'Escape':
            self.result = 'escape'
            self.audio['critters1'].stop()
            return

        # Attack, Skill and Item are only recorded here, they play out in perform_action
        self.planned[self.player] = (state, data)
        self.next_planner()

    def describe(self, char, state, data):
        # the sentence shown in the narration box while an action plays
        name = char.name.capitalize()
        if state == 'Attack':
            return f"{name} attacks {self.enemy.name}!"
        if state == 'Skill':
            return f"{name} uses {data.capitalize()} on {self.enemy.name}!"
        item_name, target = data
        return f"{name} uses {item_name} on {target.name.capitalize()}!"

    def perform_action(self, char, state, data):
        self.narration = self.describe(char, state, data)
        if state == 'Attack':
            atk_multiplier = element_data['normal'][self.enemy.element]
            damage = char.atk * atk_multiplier * self.roll_critical()
            self.enemy.health -= damage
            AttackAnimationSprite(self.enemy, self.attack_frames['scratch'], self.all_sprites)
            self.audio['scratch'].play()
            self.narration += f" {round(damage)} damage!"

        elif state == 'Skill':
            cost = abilities_data[data]['cost']
            if char.mana < cost:
                self.narration = f"{char.name.capitalize()} does not have enough mana!"
                return
            char.mana -= cost
            damage = self.apply_attack(self.enemy, data)
            self.narration += f" {round(damage)} damage!{self.crit_text()}"

        elif state == 'Item':
            item_name, target = data
            effect = item_data[item_name]['effect']
            value = item_data[item_name]['value']
            stock = next((item for item in self.inventory['items'] if item['name'] == item_name), None)
            if stock is None:
                return  # an earlier action this round used up the last one
            health_before = target.health
            mana_before = target.mana
            if effect == 'heal' and target.health > 0:
                target.health += value
            elif effect == 'revival' and target.health <= 0:
                target.health = value
            elif effect == 'mana' and target.health > 0:
                target.mana += value
            else:
                return  # the target changed since it was chosen, so the item is kept
            AttackAnimationSprite(target, self.attack_frames['green'], self.all_sprites)
            self.audio['green'].play()
            if effect == 'mana':
                self.narration += f" {round(target.mana - mana_before)} MP restored!"
            else:
                self.narration += f" {round(target.health - health_before)} HP restored!"
            stock['quantity'] -= 1
            if stock['quantity'] <= 0:
                self.inventory['items'].remove(stock)

    def roll_critical(self):
        # every attack has a chance to be a critical hit, which multiplies the damage
        self.critical = random() < crit_chance
        return crit_multiplier if self.critical else 1

    def crit_text(self):
        return ' Critical hit!' if self.critical else ''

    def apply_attack(self, target, attack):
        attack_data = abilities_data[attack]
        attack_multiplier = element_data[attack_data['element']][target.element]
        damage = attack_data['damage'] * attack_multiplier * self.roll_critical()
        target.health -= damage
        AttackAnimationSprite(target, self.attack_frames[attack_data['animation']], self.all_sprites)
        self.audio[attack_data['animation']].play()
        return damage  # handed back so the narrator can show it

    def choose_target(self, living):
        # who the enemy attacks depends on the difficulty chosen when the game was started
        level = difficulty_settings['level']
        if level == 'Easy':
            return choice(living)
        if level == 'Normal':
            weights = [(char.max_health - char.health) + 1 for char in living]  # the more health a character is missing, the more likely they are chosen
            return choices(living, weights=weights)[0]
        return min(living, key=lambda char: char.health)  # Hard, the living character with the least health

    def enemy_turn(self):
        # the enemy attacks one living party member after every party action has played
        living = [p for p in self.player_chars if p.health > 0]
        if living:
            target = self.choose_target(living)
            attack = choice(self.enemy.abilities)
            damage = self.apply_attack(target, attack)
            self.narration = f"{self.enemy.name} uses {attack.capitalize()} on {target.name.capitalize()}! {round(damage)} damage!{self.crit_text()}"
            if target.health <= 0:
                self.narration += f" {target.name.capitalize()} is down!"

    def import_assets(self):
        assets = load_battle_assets()
        self.back_surfs = assets['back']
        self.front_surfs = assets['front']
        self.bg_surfs = assets['other']
        self.simple_surfs = assets['simple']
        self.attack_frames = assets['attacks']
        self.audio = assets['audio']

    def draw_sprite_shadow(self):
        for sprite in self.all_sprites:
            if isinstance(sprite, Enemy):
                shadow_rect = self.bg_surfs['shadow'].get_rect(
                    center=sprite.rect.midbottom + pygame.Vector2(0, -10)
                )
                self.canvas.blit(self.bg_surfs['shadow'], shadow_rect)

    def draw_narration(self):
        # same box as the menu, which is hidden while the actions play
        rect = pygame.Rect(self.ui.left + 40, self.ui.top + 60, 400, 200)
        pygame.draw.rect(self.canvas, colours['white'], rect, 0, 4)
        pygame.draw.rect(self.canvas, colours['gray'], rect, 5, 4)
        lines, line = [], ''
        for word in self.narration.split(' '):
            if self.ui.font.size(line + word)[0] <= rect.width - 40:
                line += word + ' '
            else:
                lines.append(line.strip())
                line = word + ' '
        lines.append(line.strip())
        for i, text in enumerate(lines):
            surf = self.ui.font.render(text, True, colours['black'])
            y = rect.centery + (i - (len(lines) - 1) / 2) * 36
            self.canvas.blit(surf, surf.get_rect(center=(rect.centerx, y)))

    def draw_panel(self):
        # the result panel drops in from the top of the screen
        p = self.panel_progress
        lines = []
        if self.outcome == 'win':
            for char in self.player_chars:
                name = char.name.capitalize()
                if char.name in self.level_ups:
                    up = self.level_ups[char.name]
                    gains = up['gains']
                    lines.append((f"LEVEL UP!   {name}   Lv {up['old']} to Lv {up['new']}   +{self.xp_gained} XP   (total {party_xp[char.name]})", colours['red']))
                    lines.append((f"HP +{gains['health']}   MP +{gains['mana']}   ATK +{gains['atk']}   SPD +{gains['spd']}", colours['blue']))
                    if up['skills']:
                        lines.append((f"Unlocked: {', '.join(skill.capitalize() for skill in up['skills'])}", colours['blue']))
                else:
                    lines.append((f"{name}   Lv {char.level}   +{self.xp_gained} XP   (total {party_xp[char.name]})", colours['black']))
        rect = pygame.Rect(0, 0, 800, 190 + 36 * max(len(lines), len(self.player_chars)))
        rect.midtop = (battle_width // 2, round(-rect.height + (rect.height + 30) * p * p * (3 - 2 * p)))
        pygame.draw.rect(self.canvas, colours['beige'], rect, 0, 6)
        pygame.draw.rect(self.canvas, colours['brown'], rect, 5, 6)

        title = 'VICTORY!' if self.outcome == 'win' else 'DEFEAT'
        title_surf = self.big_font.render(title, True, colours['red'])
        self.canvas.blit(title_surf, title_surf.get_rect(midtop=(rect.centerx, rect.top + 20)))

        y = rect.top + 100
        if self.outcome == 'win':
            for text, colour in lines:
                surf = self.ui.font.render(text, True, colour)
                self.canvas.blit(surf, surf.get_rect(midtop=(rect.centerx, y)))
                y += 36
            rewards = ', '.join(self.rewards) if self.rewards else 'none'
            surf = self.ui.font.render(f"Rewards: {rewards}", True, colours['brown'])
            self.canvas.blit(surf, surf.get_rect(midtop=(rect.centerx, y + 12)))
        else:
            surf = self.ui.font.render('The party was wiped out.', True, colours['black'])
            self.canvas.blit(surf, surf.get_rect(midtop=(rect.centerx, y + 40)))

        if p >= 1:
            surf = self.ui.font.render('Press SPACE or click', True, colours['gray'])
            self.canvas.blit(surf, surf.get_rect(midbottom=(rect.centerx, rect.bottom - 16)))

    def update(self, dt):
        self.all_sprites.update(dt)
        if self.phase == 'planning' and self.player_active:
            self.ui.update()
        elif self.phase == 'executing' and self.result is None:
            if pygame.time.get_ticks() >= self.next_action_time:
                self.run_next_action()
        elif self.phase == 'ending' and self.result is None:
            self.update_ending(dt)

    def to_canvas(self, pos):
        # turns a position in the window into a position on the battle canvas, allowing for the scaling and black bars used in draw
        win_w, win_h = self.screen.get_size()
        scale = min(win_w / battle_width, win_h / battle_height)
        left = (win_w - battle_width * scale) / 2
        top = (win_h - battle_height * scale) / 2
        return ((pos[0] - left) / scale, (pos[1] - top) / scale)

    def draw(self):
        self.canvas.blit(self.bg_surfs['bg'], (0, 0))
        self.draw_sprite_shadow()
        self.all_sprites.draw(self.canvas)
        self.ui.draw(show_menu=self.phase == 'planning')
        self.opponent_ui.draw()
        if self.narration and (self.phase == 'executing' or self.ending_stage == 'hold'):
            self.draw_narration()
        if self.grey_amount > 0:
            # blend a greyscale copy of the screen over the colour one
            grey = pygame.transform.grayscale(self.canvas)
            grey.set_alpha(round(255 * self.grey_amount))
            self.canvas.blit(grey, (0, 0))
        if self.ending_stage == 'panel':
            self.draw_panel()

        win_w, win_h = self.screen.get_size()
        scale = min(win_w / battle_width, win_h / battle_height)
        scaled = pygame.transform.scale(self.canvas, (int(battle_width * scale), int(battle_height * scale)))
        self.screen.fill('black')
        self.screen.blit(scaled, scaled.get_rect(center=self.screen.get_rect().center))