# screen_transitions.py
import math
from settings import *
from battle.support import folder_importer, audio_importer, remove_white_background

def ease(p):
    # smooth start and finish, p runs from 0 to 1
    p = max(0, min(1, p))
    return p * p * (3 - 2 * p)

class SoftIris:
    # a black screen with a soft edged circular hole, used to wipe between scenes
    def __init__(self):
        self.step = 10    # the mask is built at 1/10 size, scaling it up blurs the edge
        self.feather = 8  # width of the soft edge in mask pixels

    def draw(self, screen, centre, progress):
        # progress 0 = the whole screen visible, 1 = the whole screen black
        if progress <= 0:
            return
        if progress >= 1:
            screen.fill((0, 0, 0))
            return
        w, h = screen.get_size()
        size = (w // self.step + 1, h // self.step + 1)
        max_radius = math.hypot(*size) + self.feather

        mask = pygame.Surface(size, pygame.SRCALPHA)
        mask.fill((0, 0, 0, 255))
        clear_radius = max_radius * (1 - progress) - self.feather
        cx, cy = centre[0] / self.step, centre[1] / self.step
        # circles from the outside in, each one more see-through, give the soft edge
        for r in range(int(clear_radius + self.feather), max(int(clear_radius), 1) - 1, -1):
            alpha = max(0, min(255, int(255 * (r - clear_radius) / self.feather)))
            pygame.draw.circle(mask, (0, 0, 0, alpha), (cx, cy), r)
        screen.blit(pygame.transform.smoothscale(mask, (w, h)), (0, 0))

class BattleTransition:
    # going into a battle: an alert over the enemy, a soft circle closing on it, then the circle opening on the battle
    # leaving a battle: the circle closes on the middle of the screen, then opens on the player in the overworld
    def __init__(self):
        images = folder_importer('..', 'images', 'ui')
        self.sounds = audio_importer('..', 'audio', 'ui')
        for sound in self.sounds.values():
            sound.set_volume(volume)
        art = remove_white_background(images['exclamation'])
        self.exclamation = pygame.transform.smoothscale_by(art, tile_size / art.get_height())
        self.iris = SoftIris()

        self.alert_time = 700  # all times are in milliseconds
        self.close_time = 700
        self.open_time = 700
        self.phase = None      # None, 'alert', 'close', 'exit_close', 'covered' or 'open'
        self.start_time = 0
        self.begin_time = 0
        self.snapshot = None
        self.enemy_rect = None
        self.open_centre = None

    def set_phase(self, phase):
        self.phase = phase
        self.start_time = pygame.time.get_ticks()

    def start(self, snapshot, enemy_rect):
        # snapshot is the frozen overworld frame, enemy_rect is where the enemy is on the screen
        self.snapshot = snapshot
        self.enemy_rect = enemy_rect
        self.begin_time = pygame.time.get_ticks()
        self.set_phase('alert')
        self.sounds['alert'].play()

    def start_exit(self, snapshot):
        # snapshot is the last frame of the battle
        self.snapshot = snapshot
        self.set_phase('exit_close')

    def open(self, centre=None):
        # centre is where the circle opens from, the middle of the screen if it is left out
        self.open_centre = centre
        self.set_phase('open')

    def update(self):
        # returns 'covered' on the frame the screen is fully black, and 'done' when the opening has finished
        elapsed = pygame.time.get_ticks() - self.start_time
        if self.phase == 'alert' and elapsed >= self.alert_time:
            self.set_phase('close')
        elif self.phase in ('close', 'exit_close') and elapsed >= self.close_time:
            self.set_phase('covered')
            return 'covered'
        elif self.phase == 'open' and elapsed >= self.open_time:
            self.phase = None
            return 'done'

    def draw(self, screen):
        elapsed = pygame.time.get_ticks() - self.start_time
        w, h = screen.get_size()
        if self.phase in ('alert', 'close'):
            screen.blit(self.snapshot, (0, 0))
            # the exclamation mark bounces over the enemy
            bounce = abs(math.sin((pygame.time.get_ticks() - self.begin_time) / 100)) * 3 * player_scale
            screen.blit(self.exclamation, self.exclamation.get_rect(midbottom=(self.enemy_rect.centerx, self.enemy_rect.top - bounce)))
        if self.phase == 'close':
            self.iris.draw(screen, self.enemy_rect.center, ease(elapsed / self.close_time))
        elif self.phase == 'exit_close':
            screen.blit(self.snapshot, (0, 0))
            self.iris.draw(screen, (w / 2, h / 2), ease(elapsed / self.close_time))
        elif self.phase == 'covered':
            screen.fill((0, 0, 0))
        elif self.phase == 'open':
            self.iris.draw(screen, self.open_centre or (w / 2, h / 2), 1 - ease(elapsed / self.open_time))


class MapFade:
    # the screen fading to black while the player leaves a map, and fading back in on the next one
    def __init__(self):
        self.fade_time = 600  # milliseconds
        self.phase = None     # None, 'out', 'covered' or 'in'
        self.start_time = 0
        self.cover = None

    def set_phase(self, phase):
        self.phase = phase
        self.start_time = pygame.time.get_ticks()

    def start_out(self):
        self.set_phase('out')

    def start_in(self):
        self.set_phase('in')

    def update(self):
        # returns 'covered' on the frame the screen is fully black, and 'done' when the fade in has finished
        elapsed = pygame.time.get_ticks() - self.start_time
        if self.phase == 'out' and elapsed >= self.fade_time:
            self.set_phase('covered')
            return 'covered'
        elif self.phase == 'in' and elapsed >= self.fade_time:
            self.phase = None
            return 'done'

    def draw(self, screen):
        elapsed = pygame.time.get_ticks() - self.start_time
        if self.phase == 'out':
            darkness = ease(elapsed / self.fade_time)
        elif self.phase == 'covered':
            darkness = 1
        elif self.phase == 'in':
            darkness = 1 - ease(elapsed / self.fade_time)
        else:
            return
        if self.cover is None or self.cover.get_size() != screen.get_size():
            self.cover = pygame.Surface(screen.get_size())  # a plain black surface
        self.cover.set_alpha(round(255 * darkness))
        screen.blit(self.cover, (0, 0))