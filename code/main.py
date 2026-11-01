import pygame
from settings import *
import os
import copy
from player import Player
from sprites import *
from battle.battle import Battle, load_battle_assets
from pytmx.util_pygame import load_pygame
from groups import AllSprites
from dialogue import dialogue
from inventory_ui import InventoryUI
from screen_transitions import BattleTransition, MapFade
from battle.support import remove_white_background
from menus import ButtonMenu, SettingsScreen, MapScreen, Toolbar, build_map_picture

class Game:
    def __init__(self):
        # setup
        pygame.init()
        self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        #self.screen = pygame.display.set_mode((window_width,window_height))
        pygame.display.set_caption('RPG')
        self.clock = pygame.time.Clock()
        self.running = True
        self.font = pygame.font.Font('../data/fonts/PixelOperator.ttf', round(window_height / 27)) # sets the font for text
        self.was_near_npc = False # this prevents the player from ending up in an infinite cycle of dialogue
        self.was_near_enemy = False # stops a battle restarting straight after escaping
        self.game_state = 'start_menu'
        self.battle = None
        self.inventory_open = False
        self.inventory_tab = 'items'
        self.inventory_index = 0
        self.inventory_ui = InventoryUI(inventory)
        
        # preload the battle assets and set up the battle transition
        load_battle_assets()
        self.transition = BattleTransition()
        
        # menus
        self.start_menu = ButtonMenu('Mizu Adventura', ['Continue', 'New Game', 'Settings', 'Quit'], 'start', 'Main Menu')
        self.pause_menu = ButtonMenu('Pause Menu', ['Resume', 'Save', 'Settings', 'Quit'], 'pause')
        self.game_over_menu = ButtonMenu('Game Over.', ['Retry', 'Save & Quit'], 'gameover')
        self.difficulty_menu = ButtonMenu('Select Difficulty', difficulty_options, 'start')
        self.ending_menu = ButtonMenu('The End', ['Main Menu'], 'gameover')
        self.settings_screen = SettingsScreen(self.set_volume)
        self.settings_from = 'start_menu'  # the screen settings goes back to
        self.map_screen = MapScreen()
        self.toolbar = Toolbar()
        self.destination_pos = None
        self.pause_snapshot = None
        self.starting_inventory = copy.deepcopy(inventory)  # what a new game resets the inventory to
        self.refresh_start_menu()

        # groups
        self.all_sprites = AllSprites()
        self.collision_sprites = pygame.sprite.Group()
        self.npc_sprites= pygame.sprite.Group()
        self.enemy_sprites = pygame.sprite.Group()
        self.trail = []  # points the leader has walked through, newest last, the followers walk along it

        self.exits = []  # rectangles in the current map that lead to another map
        self.exit_ready = True
        self.pending_map = None
        self.current_map = 'starter.tmx'
        self.fade = MapFade()

        # saving
        self.autosave_interval = 60000  # milliseconds between automatic saves
        self.last_autosave = 0
        self.saved_at = -5000  # when the last save happened, so the Game saved banner can be shown

        # dialogue
        self.dialogue_active = False
        self.current_npc = None
        self.current_line_index = 0
        self.nearby_npc = None
        self.battle_triggered = False
        self.triggered_enemy = None

        # the map is built when a game is started, see new_game

        # sprites

    def setup(self, map_name='starter.tmx', spawn='Player'):
        # spawn is the name of the point in the map's Entities layer where the player starts

        map = load_pygame(f'../data/maps/{map_name}')
        self.current_map = map_name
        self.current_spawn = spawn

        map_width = map.width * tile_size
        map_height = map.height * tile_size
        self.all_sprites.set_map_size(map_width, map_height)

        for x,y, image in map.get_layer_by_name('Ground').tiles():
            image = pygame.transform.scale_by(image, scale)
            Sprite((x*raw_tile_size*scale,y*raw_tile_size*scale), image, self.all_sprites)

        for x,y, image in map.get_layer_by_name('Foreground').tiles():
            image = pygame.transform.scale_by(image, scale)
            Sprite((x*raw_tile_size*scale,y*raw_tile_size*scale), image, self.all_sprites, ground=False)
            
        for obj in map.get_layer_by_name('Objects'):
            if obj.image is None:
                continue  # a rectangle or point on this layer has no picture to draw
            image = pygame.transform.scale_by(obj.image, scale)
            #print(obj.x, obj.y, obj.width, obj.height)
            #print(image.get_size())
            Sprite((round(obj.x*scale), round(obj.y*scale)), image, self.all_sprites, ground=False)

        for obj in map.get_layer_by_name('Collisions'):
            #print(f"Collision object: {obj.name}, position: ({obj.x}, {obj.y}), size: ({obj.width}, {obj.height})")
            # rotated rectangles and polygons are not supported by pygame's rect collision detection
            if obj.rotation != 0:
                print(f"Warning: Rotated collision object at {obj.x}, {obj.y}")
            # ignore polygons
            if hasattr(obj, "points") and obj.points:
                print("Polygon collision not supported")
                print(
                        obj.image.get_size(),
                        image.get_size(),
                        obj.x,
                        obj.y
                    )
            Collision_sprite((round(obj.x*scale), round(obj.y*scale)), pygame.Surface((obj.width*scale, obj.height*scale)), self.collision_sprites)

        self.destination_pos = None  # stays None if the map has no MapMarker object

        for marker in map.get_layer_by_name('Entities'):
            if marker.name == spawn:
                self.player = Player((marker.x*scale, marker.y*scale), self.all_sprites, self.collision_sprites)
            elif marker.name.lower() in party_data and marker.name.lower() not in active_party:  # a party member who has not joined yet stands in the map to be talked to
                NPC((marker.x*scale, marker.y*scale), pygame.transform.scale_by(pygame.image.load(f'../images/{marker.name.lower()}/D0.png').convert_alpha(), player_scale), (self.all_sprites, self.npc_sprites), marker.name)
            elif marker.name in enemy_data:
                OverworldEnemy((marker.x*scale, marker.y*scale), self.load_enemy_image(marker.name), (self.all_sprites, self.enemy_sprites), marker.name)
            elif marker.name == 'MapMarker':
                self.destination_pos = (marker.x, marker.y)  # shown on the map once Aurelia has marked it

        self.map_screen.set_map(build_map_picture(map), self.destination_pos)

        # rectangles that lead to another map, each has a target (the map file) and a spawn (the point to arrive at in that map)
        self.exits = []
        try:
            for obj in map.get_layer_by_name('Exits'):
                rect = pygame.Rect(round(obj.x * scale), round(obj.y * scale), round(obj.width * scale), round(obj.height * scale))
                self.exits.append((rect, obj.properties['target'], obj.properties['spawn']))
        except ValueError:
            pass  # this map has no exits

    def load_enemy_image(self, name):
        # the overworld picture for an enemy: its own file in images/enemies if there is one,
        # otherwise its battle picture shrunk to the same height as the error image, otherwise the error image
        error = remove_white_background(pygame.image.load('../images/enemies/no_image_enemy.png').convert_alpha())
        error = pygame.transform.scale_by(error, player_scale)
        for folder in ('enemies', 'front'):
            for file in os.listdir(f'../images/{folder}'):
                stem, ext = os.path.splitext(file)
                if stem.lower() == name.lower() and ext.lower() in ('.png', '.jpg', '.jpeg'):
                    surf = remove_white_background(pygame.image.load(f'../images/{folder}/{file}').convert_alpha())
                    if folder == 'front':
                        return pygame.transform.smoothscale_by(surf, error.get_height() / surf.get_height())
                    return pygame.transform.scale_by(surf, player_scale)
        return error

    def new_game(self):
        # wipes the world and the party's progress, then builds the map again
        for group in (self.all_sprites, self.collision_sprites, self.npc_sprites, self.enemy_sprites):
            group.empty()
        self.trail.clear()  # reset the trail
        inventory['items'] = copy.deepcopy(self.starting_inventory['items'])
        inventory['gear'] = copy.deepcopy(self.starting_inventory['gear'])
        for name in party_xp:
            party_xp[name] = 0
        active_party[:] = ['mizu']  # changed in place so every file sees the new list
        self.inventory_ui.tab = 'items'
        self.inventory_ui.index = 0
        self.inventory_open = False
        self.dialogue_active = False
        self.current_npc = None
        self.current_line_index = 0
        self.nearby_npc = None
        self.was_near_npc = False
        self.was_near_enemy = False
        self.battle_triggered = False
        self.triggered_enemy = None
        self.last_autosave = pygame.time.get_ticks()
        self.setup()
        self.game_state = 'overworld'
        for name in active_party[1:]:  # anyone already in the party starts beside the leader, then walks to their place
            self.add_follower(name, self.player.rect.center)

    def change_map(self, map_name, spawn):
        # builds another map and puts the player at the point called spawn in it, the party comes along
        for group in (self.all_sprites, self.collision_sprites, self.npc_sprites, self.enemy_sprites):
            group.empty()
        self.trail.clear()
        self.was_near_npc = False
        self.was_near_enemy = False
        self.setup(map_name, spawn)
        for name in active_party[1:]:
            self.add_follower(name, self.player.rect.center)

    def check_exits(self):
        # walking into an exit rectangle fades the screen to black and then moves the player to the map the exit leads to
        touching = None
        for rect, target, spawn in self.exits:
            if self.player.hitbox_rect.colliderect(rect):
                touching = (target, spawn)
                break
        if touching is None:
            self.exit_ready = True  # the player is clear of every exit, so the next one counts
        elif self.exit_ready and not self.dialogue_active:
            self.exit_ready = False  # stops the player bouncing straight back if they arrive on top of an exit
            self.pending_map = touching
            self.fade.start_out()
            self.game_state = 'map_fade_out'

    def checksum(self, lines):
        # a total worked out from every character in the save, a file that has been edited no longer adds up
        return sum(ord(char) * (i + 1) for i, char in enumerate('\n'.join(lines))) % 65521

    def write_items(self, items):
        # [{'name': 'Potion', 'quantity': 3}, ...] as the text 'Potion:3,Ether:2'
        return ','.join(f"{item['name']}:{item['quantity']}" for item in items)

    def read_items(self, text, kind):
        # the text written by write_items turned back into a list, an item that does not exist or has no quantity is rejected
        found = []
        for entry in text.split(',') if text else []:
            name, quantity = entry.rsplit(':', 1)
            if item_data[name]['type'] != kind or int(quantity) < 1:
                raise ValueError('bad item')
            found.append({'name': name, 'quantity': int(quantity)})
        return found

    def save_game(self):
        # one value to a line in save.txt, the last line is the checksum
        lines = [
            difficulty_settings['level'],
            self.current_map,
            self.current_spawn,
            str(round(self.player.hitbox_rect.centerx)),
            str(round(self.player.hitbox_rect.centery)),
            ','.join(active_party),
            ','.join(str(party_xp[name]) for name in party_xp),
            self.write_items(inventory['items']),
            self.write_items(inventory['gear']),
        ]
        with open('save.tmp', 'w') as save_file:  # written to a temporary file first, so a crash part way through cannot damage the old save
            save_file.write('\n'.join(lines) + '\n' + str(self.checksum(lines)))
        os.replace('save.tmp', 'save.txt')
        self.saved_at = pygame.time.get_ticks()

    def load_game(self):
        # rebuilds the game from save.txt. Returns True once a save has been loaded, otherwise False and load_message says why
        try:
            with open('save.txt') as save_file:
                lines = save_file.read().split('\n')
        except OSError:
            self.load_message = 'No save found'
            return False
        try:
            if len(lines) != 10 or int(lines[9]) != self.checksum(lines[:9]):
                raise ValueError('the file has been changed')
            difficulty, map_name, spawn, x, y, party, xp, items, gear = lines[:9]
            x, y = int(x), int(y)
            party = party.split(',')
            xp = [int(value) for value in xp.split(',')]
            saved_items = self.read_items(items, 'item')
            saved_gear = self.read_items(gear, 'gear')
            if difficulty not in difficulty_options or not os.path.exists(f'../data/maps/{map_name}'):
                raise ValueError('unknown difficulty or map')
            if party[0] != 'mizu' or len(set(party)) != len(party) or len(party) > 4 or any(name not in party_data for name in party):
                raise ValueError('the party is not valid')
            if len(xp) != len(party_xp) or min(xp) < 0:
                raise ValueError('the xp is not valid')

            self.new_game()  # clears the world and the party, the saved values go in over the top
            difficulty_settings['level'] = difficulty
            active_party[:] = party
            for name, value in zip(party_xp, xp):
                party_xp[name] = value
            inventory['items'] = saved_items
            inventory['gear'] = saved_gear
            self.change_map(map_name, spawn)
            if not self.player.alive():
                raise ValueError('the spawn point is not in the map')
            # the player stands where they saved, unless that place is outside the map or inside a wall
            self.player.hitbox_rect.center = (x, y)
            outside = not (0 <= x <= self.all_sprites.map_width and 0 <= y <= self.all_sprites.map_height)
            if outside or any(sprite.rect.colliderect(self.player.hitbox_rect) for sprite in self.collision_sprites):
                self.player.hitbox_rect.center = self.player.rect.center  # back to the spawn point
            self.player.rect.center = self.player.hitbox_rect.center
            self.trail.clear()
            for follower in [sprite for sprite in self.all_sprites if isinstance(sprite, Follower)]:
                follower.rect.center = self.player.rect.center
            return True
        except (ValueError, IndexError, KeyError, OSError):
            self.load_message = 'Save file is corrupted'
            self.game_state = 'start_menu'
            return False

    def refresh_start_menu(self):
        # Continue can only be chosen when there is a save file to continue from
        if os.path.exists('save.txt'):
            self.start_menu.disabled.pop('Continue', None)
        else:
            self.start_menu.disabled['Continue'] = 'No save found'
        self.start_menu.reset()

    def set_volume(self, value):
        # called by the volume slider, the music and the alert sound change straight away, battles read sound_settings when they start
        pygame.mixer.music.set_volume(value)
        for sound in self.transition.sounds.values():
            sound.set_volume(value)

    def snapshot_world(self):
        # a clean picture of the overworld (no inventory, dialogue or buttons) to show dimmed behind a menu
        self.screen.fill('black')
        self.all_sprites.draw(self.player.rect.center)
        self.pause_snapshot = self.screen.copy()

    def open_pause(self):
        self.snapshot_world()
        self.pause_menu.reset()
        self.game_state = 'paused'

    def open_map(self):
        self.snapshot_world()
        self.map_screen.open(self.player.rect.center, 'aurelia' in active_party)  # the marked place is only shown once Aurelia has joined
        self.game_state = 'map'

    def open_settings(self, came_from):
        self.settings_from = came_from
        self.settings_screen.open()
        self.game_state = 'settings'

    def to_title(self):
        pygame.mixer.music.stop()
        self.transition.phase = None  # a finished battle transition must not stay over the next game
        self.refresh_start_menu()
        self.game_state = 'start_menu'

    def handle_start_menu(self, choice):
        if choice == 'New Game':
            self.difficulty_menu.reset()
            self.difficulty_menu.index = 1  # starts on Normal
            self.game_state = 'difficulty'
        elif choice == 'Continue':
            if self.load_game():
                self.game_state = 'overworld'
            else:
                self.start_menu.message = self.load_message
        elif choice == 'Settings':
            self.open_settings('start_menu')
        elif choice == 'Quit':
            self.running = False

    def handle_pause_menu(self, choice):
        if choice == 'Resume':
            self.game_state = 'overworld'
        elif choice == 'Save':
            self.save_game()
        elif choice == 'Settings':
            self.open_settings('paused')
        elif choice == 'Quit':
            self.to_title()

    def handle_game_over(self, choice):
        if choice == 'Retry':
            # the same fight again with the party back at full health
            pygame.mixer.stop()
            self.battle = Battle(self.triggered_enemy.name, self.screen, inventory)
            self.transition.open()
            self.game_state = 'battle'
        elif choice == 'Save & Quit':
            self.save_game()
            self.triggered_enemy = None
            self.to_title()

    def handle_overworld_event(self, event):
        # the three toolbar buttons and their keys, then dialogue and the inventory
        action = None
        if not self.dialogue_active:
            action = self.toolbar.handle_event(event)
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    action = 'close_inventory' if self.inventory_open else 'menu'
                elif event.key == pygame.K_i:
                    action = 'inventory'
                elif event.key == pygame.K_m:
                    action = 'map'

        if action == 'close_inventory':
            self.inventory_open = False
        elif action == 'menu':
            self.inventory_open = False
            self.open_pause()
        elif action == 'inventory':
            self.inventory_open = not self.inventory_open
            self.inventory_index = 0  # reset selection when opening/closing
        elif action == 'map':
            self.inventory_open = False
            self.open_map()

        clicked = event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
        if self.dialogue_active and (clicked or (event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE)):
            self.advance_dialogue()
        elif self.inventory_open:
            if self.inventory_ui.handle_mouse(event) == 'close':
                self.inventory_open = False

        if event.type == pygame.KEYDOWN and self.inventory_open:
            if event.key == pygame.K_LEFT:
                self.inventory_ui.switch_tab(-1)
            if event.key == pygame.K_RIGHT:
                self.inventory_ui.switch_tab(1)
            if event.key == pygame.K_UP:
                self.inventory_ui.move_selection(-1)
            if event.key == pygame.K_DOWN:
                self.inventory_ui.move_selection(1)

    def advance_dialogue(self):
        # shows the next line of the conversation, or ends it after the last line
        lines = dialogue[self.current_npc.name]
        if self.current_line_index + 1 < len(lines):
            self.current_line_index += 1
        else:
            self.end_dialogue()

    def end_dialogue(self):
        # called when the last line of an NPC's dialogue has been read
        name = self.current_npc.name.lower()
        if name in party_data and name not in active_party:
            active_party.append(name)  # an NPC who is also a party member joins the party when she has finished talking
            self.add_follower(name, self.current_npc.rect.center)  # she starts following from where she was standing
            self.current_npc.kill()    # and leaves the overworld
        self.dialogue_active = False
        self.current_npc = None
        self.current_line_index = 0

    
    def add_follower(self, name, pos):
        Follower(pos, name, self.all_sprites, self.trail)

    def record_trail(self):
        # remembers the path the leader has walked, the followers walk along it
        pos = pygame.Vector2(self.player.rect.center)
        if not self.trail or pos.distance_to(self.trail[-1]) >= trail_step:
            self.trail.append(pos)
            if len(self.trail) > trail_limit:
                self.trail.pop(0)

    def check_npc_proximity(self):
        self.nearby_npc = None
        for npc in self.npc_sprites:
            if self.player.hitbox_rect.inflate(interaction_range, interaction_range).colliderect(npc.rect):
                self.nearby_npc = npc
                break
        is_near_now = self.nearby_npc is not None

        #only triggers if the player has moved from not near to near an NPC
        if is_near_now and not self.was_near_npc and not self.dialogue_active:
            self.dialogue_active = True
            self.current_npc = npc
            self.current_line_index = 0
        self.was_near_npc = is_near_now

    def check_enemy_proximity(self):
        near_enemy = None
        for enemy in self.enemy_sprites:
            if self.player.hitbox_rect.inflate(interaction_range, interaction_range).colliderect(enemy.rect):
                near_enemy = enemy
                break
        is_near_now = near_enemy is not None

        # only triggers if the player has moved from not near to near an enemy
        if is_near_now and not self.was_near_enemy and not self.battle_triggered:
            print("Battle triggered!")
            self.battle_triggered = True
            self.triggered_enemy = near_enemy
        self.was_near_enemy = is_near_now

    def wrap_text(self, text, font, max_width):
        words = text.split(' ')
        lines = []
        current_line = ""
        for word in words:
            test_line = current_line + word + " "
            if font.size(test_line)[0] <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line.strip())
                current_line = word + " "
        if current_line:
            lines.append(current_line.strip())
        return lines

    def draw_save_banner(self):
        # Game saved is shown at the top of the screen for two seconds after every save, fading out over the last half second
        age = pygame.time.get_ticks() - self.saved_at
        if age >= 2000:
            return
        text = self.font.render('Game saved', True, colours['brown'])
        banner = pygame.Surface((text.get_width() + 60, text.get_height() + 30), pygame.SRCALPHA)
        pygame.draw.rect(banner, colours['beige'], banner.get_rect(), border_radius=10)
        pygame.draw.rect(banner, colours['brown'], banner.get_rect(), 3, border_radius=10)
        banner.blit(text, text.get_rect(center=banner.get_rect().center))
        banner.set_alpha(255 if age < 1500 else round(255 * (2000 - age) / 500))
        self.screen.blit(banner, banner.get_rect(midtop=(self.screen.get_width() // 2, 20)))

    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000

            if self.game_state == 'overworld':
                if not self.dialogue_active and not self.battle_triggered:
                    self.check_npc_proximity()
                    self.check_enemy_proximity()

                if self.battle_triggered:
                    # freeze this frame and play the alert and closing circle over it
                    self.transition.start(self.screen.copy(), self.triggered_enemy.rect.move(self.all_sprites.offset))
                    self.game_state = 'transition_in'
                    self.battle_triggered = False

            # event loop
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

                if self.game_state == 'start_menu':
                    self.handle_start_menu(self.start_menu.handle_event(event))
                elif self.game_state == 'paused':
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        self.game_state = 'overworld'
                    else:
                        self.handle_pause_menu(self.pause_menu.handle_event(event))
                elif self.game_state == 'settings':
                    if self.settings_screen.handle_event(event) == 'close':
                        self.game_state = self.settings_from
                elif self.game_state == 'map':
                    if self.map_screen.handle_event(event) == 'close':
                        self.game_state = 'overworld'
                elif self.game_state == 'game_over':
                    self.handle_game_over(self.game_over_menu.handle_event(event))
                elif self.game_state == 'difficulty':
                    if (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE) or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 3):
                        self.game_state = 'start_menu'
                    else:
                        choice = self.difficulty_menu.handle_event(event)
                        if choice:
                            difficulty_settings['level'] = choice
                            self.new_game()
                elif self.game_state == 'game_complete':
                    if self.ending_menu.handle_event(event) == 'Main Menu':
                        self.to_title()
                elif self.game_state == 'overworld':
                    self.handle_overworld_event(event)

            if self.game_state == 'overworld':
                # update
                self.player.update(dt, can_move=not self.dialogue_active and not self.inventory_open)
                self.record_trail()  # followers walk along the path the leader has taken
                for sprite in self.all_sprites:
                    if sprite is not self.player:
                        sprite.update(dt)
                self.check_exits()
                if pygame.time.get_ticks() - self.last_autosave >= self.autosave_interval and not self.dialogue_active:
                    self.save_game()
                    self.last_autosave = pygame.time.get_ticks()
                # audio
                if not pygame.mixer.music.get_busy():
                    pygame.mixer.music.load('../audio/bg music/forest1.mp3')
                    pygame.mixer.music.set_volume(sound_settings['volume'])
                    pygame.mixer.music.play(-1)
                # draw
                self.screen.fill('black')
                self.all_sprites.draw(self.player.rect.center)
                #for sprite in self.collision_sprites:
                    #pygame.draw.rect(self.screen, "red", sprite.rect.move(self.all_sprites.offset), 2) #this is to see hitboxes ingame, remove for final

                if self.dialogue_active:
                    box_height = 40 + 3 * self.font.get_linesize()
                    box_rect = pygame.Rect(50, window_height - box_height - round(window_height * 0.03), window_width - 100, box_height)
                    pygame.draw.rect(self.screen, "black", box_rect)
                    pygame.draw.rect(self.screen, "white", box_rect, 2)
                    text = dialogue[self.current_npc.name][self.current_line_index]
                    lines = self.wrap_text(text, self.font, box_rect.width - 40)
                    for i, line in enumerate(lines):
                        text_surf = self.font.render(line, True, "white")
                        self.screen.blit(text_surf, (box_rect.x + 20, box_rect.y + 20 + i * self.font.get_linesize()))

                if self.inventory_open:
                    self.inventory_ui.draw(self.screen)

                if not self.dialogue_active:
                    self.toolbar.draw(self.screen)

                self.draw_save_banner()

                # the circle opening over the overworld after a battle
                self.transition.draw(self.screen)
                self.transition.update()

            elif self.game_state == 'transition_in':
                # the overworld is frozen while the alert plays and the circle closes on the enemy
                self.transition.draw(self.screen)
                if self.transition.update() == 'covered':
                    pygame.mixer.music.stop()  # the screen is fully black here, so the cut is hidden
                    self.battle = Battle(self.triggered_enemy.name, self.screen, inventory)
                    self.transition.open()
                    self.game_state = 'battle'

            elif self.game_state == 'battle':
                if self.transition.phase != 'open':  # the battle waits until the circle has opened
                    self.battle.update(dt)
                self.battle.draw()
                self.transition.draw(self.screen)
                self.transition.update()

                if self.battle.result:
                    # the circle closes over the last battle frame, then the overworld opens
                    self.transition.start_exit(self.screen.copy())
                    self.game_state = 'transition_out'

            elif self.game_state == 'transition_out':
                self.transition.draw(self.screen)
                if self.transition.update() == 'covered':
                    pygame.mixer.stop()  # cuts off the win or defeat sound if it is still playing
                    if self.battle.result == 'lose':
                        # the whole party has fallen, the Game Over screen is shown instead of the overworld
                        self.battle = None
                        self.game_over_menu.reset()
                        self.game_state = 'game_over'
                    else:
                        last_boss = self.battle.result == 'win' and self.triggered_enemy.name == 'King Dragon'
                        if self.battle.result == 'win':
                            self.triggered_enemy.kill()
                        self.triggered_enemy = None
                        self.battle = None
                        if last_boss:
                            # the game ends here, the closing screen leads back to the main menu
                            self.ending_menu.reset()
                            self.game_state = 'game_complete'
                        else:
                            self.game_state = 'overworld'
                            player_pos = pygame.Vector2(self.player.rect.center) + self.all_sprites.offset
                            self.transition.open(player_pos)


            elif self.game_state == 'start_menu':
                self.start_menu.draw(self.screen)

            elif self.game_state == 'paused':
                self.pause_menu.draw(self.screen, self.pause_snapshot)
                self.draw_save_banner()

            elif self.game_state == 'settings':
                self.settings_screen.draw(self.screen, self.pause_snapshot if self.settings_from == 'paused' else None)

            elif self.game_state == 'map':
                self.map_screen.draw(self.screen, self.pause_snapshot)

            elif self.game_state == 'game_over':
                self.game_over_menu.draw(self.screen)

            elif self.game_state == 'difficulty':
                self.difficulty_menu.draw(self.screen)

            elif self.game_state == 'game_complete':
                self.ending_menu.draw(self.screen)

            elif self.game_state == 'map_fade_out':
                # the world is frozen while the screen fades to black, then the next map is built
                self.screen.fill('black')
                self.all_sprites.draw(self.player.rect.center)
                self.fade.draw(self.screen)
                if self.fade.update() == 'covered':
                    self.change_map(*self.pending_map)
                    self.fade.start_in()
                    self.game_state = 'map_fade_in'

            elif self.game_state == 'map_fade_in':
                # the new map fades in from black before the player can move
                self.screen.fill('black')
                self.all_sprites.draw(self.player.rect.center)
                self.fade.draw(self.screen)
                if self.fade.update() == 'done':
                    self.game_state = 'overworld'

            pygame.display.update()

        pygame.quit()  # only after the loop ends
        
if __name__ == '__main__':
    game = Game()
    game.run()