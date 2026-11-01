# menus.py
# every screen made of buttons: start menu, pause menu, settings, game over and the map, plus the overworld toolbar
import math
from settings import *

# fonts, the Design section asks for a decorative serif for titles and a plain sans serif for the buttons
serif_fonts = 'georgia,cambria,timesnewroman,times,serif'
sans_fonts = 'segoeui,arial,helvetica,dejavusans,sans'

def make_font(names, size, bold=False, italic=False):
    return pygame.font.SysFont(names, size, bold=bold, italic=italic)

# one look for each kind of screen, (fill, border, text) for a button and for the selected button
styles = {
    'start':    {'button': ('#161616', '#C9722B', '#FFFFFF'), 'selected': ('#B30000', '#6E0000', '#FFFFFF'), 'title': '#1B1208'},
    'pause':    {'button': ('#262626', '#7A4A1E', '#F3E9D2'), 'selected': ('#B81414', '#6E0000', '#FFFFFF'), 'title': '#2A1A0A'},
    'gameover': {'button': ('#141414', '#C9722B', '#F3E3C3'), 'selected': ('#B30000', '#C9722B', '#FFFFFF'), 'title': '#D40000'},
}
disabled_look = ('#2E2E2E', '#4A4A4A', '#7A7A7A')


class ButtonMenu:
    # a title with a column of buttons. Up/down (or W/S) and space/enter, or the mouse: hovering selects, clicking chooses
    def __init__(self, title, options, style='pause', subtitle=''):
        self.title = title
        self.subtitle = subtitle
        self.options = options
        self.style = style
        self.index = 0
        self.disabled = {}   # option -> the message shown when the player tries to choose it
        self.message = ''    # one line of feedback under the buttons
        self.body_size = (0, 0)  # room reserved above the buttons (pause style) for the owner to draw into
        self.body_draw = None    # function(screen, rect) the owner provides to draw that room
        self.rects = []
        self.panel = None
        self.reset()

    def reset(self):
        self.message = ''
        self.index = 0
        self._move(0)

    # input
    def _move(self, step):
        # moves the selection, skipping buttons that are switched off
        count = len(self.options)
        for _ in range(count):
            self.index = (self.index + step) % count
            if self.options[self.index] not in self.disabled:
                return
            if step == 0:
                step = 1

    def _hit(self, pos):
        self.layout(pygame.display.get_surface().get_size())
        for i, rect in enumerate(self.rects):
            if rect.collidepoint(pos):
                return i
        return None

    def _choose(self, i):
        option = self.options[i]
        if option in self.disabled:
            self.message = self.disabled[option]
            return None
        return option

    def handle_event(self, event):
        # returns the chosen option as text, or None if nothing was chosen
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self._move(-1)
                self.message = ''
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self._move(1)
                self.message = ''
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self._choose(self.index)
        elif event.type == pygame.MOUSEMOTION:
            i = self._hit(event.pos)
            if i is not None and self.options[i] not in self.disabled and i != self.index:
                self.index = i
                self.message = ''
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            i = self._hit(event.pos)
            if i is not None:
                if self.options[i] not in self.disabled:
                    self.index = i
                return self._choose(i)
        return None

    # layout
    def layout(self, size):
        w, h = size
        button_w = max(round(w * 0.17), 240)
        button_h = round(h * 0.052)
        gap = round(button_h * 0.45)
        count = len(self.options)
        stack_h = count * button_h + (count - 1) * gap
        self.title_font = make_font(serif_fonts, round(h / (20 if self.style == 'pause' else 11)), italic=self.style == 'start')
        self.sub_font = make_font(serif_fonts, round(h / 15))
        self.button_font = make_font(sans_fonts, round(h / 38))
        self.small_font = make_font(sans_fonts, round(h / 50))

        if self.style == 'pause':
            pad = round(h * 0.045)
            title_h = self.title_font.get_linesize()
            body_w, body_h = self.body_size
            panel_w = max(round(w * 0.22), button_w + 2 * pad, body_w + 2 * pad)
            panel_h = round(pad + title_h + pad * 0.5 + (body_h + pad * 0.5 if body_h else 0) + stack_h + pad * 0.4 + self.small_font.get_linesize())
            self.panel = pygame.Rect(0, 0, panel_w, panel_h)
            self.panel.center = (w // 2, h // 2)
            self.title_pos = (self.panel.centerx, round(self.panel.top + pad + title_h / 2))
            top = self.panel.top + pad + title_h + pad * 0.5
            self.body_rect = pygame.Rect(0, 0, body_w, body_h)
            self.body_rect.midtop = (self.panel.centerx, round(top))
            stack_top = round(top + (body_h + pad * 0.5 if body_h else 0))
        elif self.style == 'start':
            self.panel = None
            self.title_pos = (w // 2, round(h * 0.285))
            self.sub_pos = (w // 2, round(h * 0.285 + self.title_font.get_linesize() * 0.62))
            stack_top = round(h * 0.50)
        else:  # gameover
            self.panel = None
            self.title_pos = (w // 2, round(h * 0.34))
            stack_top = round(h * 0.50)

        self.rects = [pygame.Rect(0, 0, button_w, button_h) for _ in self.options]
        for i, rect in enumerate(self.rects):
            rect.midtop = (w // 2, stack_top + i * (button_h + gap))
        self.message_pos = (w // 2, stack_top + stack_h + round(h * 0.03))
        self.radius = round(button_h * 0.22)

    # drawing
    def draw_background(self, screen, snapshot=None):
        w, h = screen.get_size()
        if self.style == 'start':
            screen.blit(start_backdrop(w, h), (0, 0))
        elif self.style == 'gameover':
            screen.fill('#141414')
        elif snapshot is not None:
            screen.blit(snapshot, (0, 0))
            dim = pygame.Surface((w, h))
            dim.set_alpha(90)
            screen.blit(dim, (0, 0))
        else:
            screen.blit(start_backdrop(w, h), (0, 0))

    def draw(self, screen, snapshot=None):
        # snapshot is a frozen frame shown behind the pause style panel
        self.layout(screen.get_size())
        self.draw_background(screen, snapshot)
        style = styles[self.style]

        if self.panel:
            pygame.draw.rect(screen, '#F2DDAA', self.panel, border_radius=round(self.panel.height * 0.09))
            pygame.draw.rect(screen, '#8A5424', self.panel, 3, border_radius=round(self.panel.height * 0.09))
            if self.body_draw and self.body_rect.height:
                self.body_draw(screen, self.body_rect)

        title = self.title_font.render(self.title, True, style['title'])
        screen.blit(title, title.get_rect(center=self.title_pos))
        if self.style == 'start' and self.subtitle:
            sub = self.sub_font.render(self.subtitle, True, style['title'])
            screen.blit(sub, sub.get_rect(center=self.sub_pos))

        for i, (option, rect) in enumerate(zip(self.options, self.rects)):
            if option in self.disabled:
                fill, border, text_colour = disabled_look
            elif i == self.index:
                fill, border, text_colour = style['selected']
            else:
                fill, border, text_colour = style['button']
            if not (self.style == 'gameover' and i != self.index and option not in self.disabled):
                pygame.draw.rect(screen, fill, rect, border_radius=self.radius)
            pygame.draw.rect(screen, border, rect, 2, border_radius=self.radius)
            text = self.button_font.render(option, True, text_colour)
            screen.blit(text, text.get_rect(center=rect.center))

        if self.message:
            colour = '#F3E3C3' if self.style == 'gameover' else '#2A1A0A'
            text = self.small_font.render(self.message, True, colour)
            screen.blit(text, text.get_rect(midtop=self.message_pos))


_backdrop_cache = {}

def start_backdrop(w, h):
    # the parchment behind the start menu. Put your own picture at ../images/ui/start_menu.png and it is used instead
    if (w, h) not in _backdrop_cache:
        path = '../images/ui/start_menu.png'
        if os.path.exists(path):
            picture = pygame.image.load(path).convert()
            surf = pygame.transform.smoothscale(picture, (w, h))
        else:
            surf = pygame.Surface((w, h))
            surf.fill('#E8D3A0')
            for i in range(0, h, 4):  # a faint vertical shading so it is not a flat colour
                shade = abs(i - h / 2) / (h / 2)
                pygame.draw.line(surf, (round(232 - 38 * shade ** 2), round(211 - 44 * shade ** 2), round(160 - 50 * shade ** 2)), (0, i), (w, i), 4)
            frame = pygame.Rect(0, 0, round(w * 0.96), round(h * 0.9))
            frame.center = (w // 2, h // 2)
            pygame.draw.rect(surf, '#8A5A2B', frame, 4, border_radius=round(h * 0.04))
            inner = frame.inflate(-round(w * 0.02), -round(h * 0.03))
            pygame.draw.rect(surf, '#B98A4E', inner, 2, border_radius=round(h * 0.03))
        _backdrop_cache[(w, h)] = surf
    return _backdrop_cache[(w, h)]


# settings
class SettingsScreen:
    # Key Binds (view only) and Volume, reached from the start menu and the pause menu
    binds = [('Move', 'W A S D'), ('Talk / next line', 'Space'), ('Inventory', 'I'), ('Map', 'M'), ('Pause menu', 'Esc'), ('Menus', 'Up / Down + Space')]

    def __init__(self, on_volume):
        self.on_volume = on_volume   # called with the new volume (0 to 1) every time it changes
        self.menus = {
            'menu': ButtonMenu('Settings', ['Key Binds', 'Volume', 'Back'], 'pause'),
            'keys': ButtonMenu('Key Binds', ['Back'], 'pause'),
            'volume': ButtonMenu('Volume', ['Back'], 'pause'),
        }
        self.menus['keys'].body_draw = self.draw_keys
        self.menus['volume'].body_draw = self.draw_volume
        self.view = 'menu'
        self.dragging = False

    def open(self):
        self.view = 'menu'
        self.dragging = False
        for menu in self.menus.values():
            menu.reset()

    def prepare(self, size):
        w, h = size
        self.menus['keys'].body_size = (round(w * 0.26), len(self.binds) * round(h * 0.045))
        self.menus['volume'].body_size = (round(w * 0.26), round(h * 0.14))

    def bar_rect(self):
        menu = self.menus['volume']
        menu.layout(pygame.display.get_surface().get_size())
        body = menu.body_rect
        return pygame.Rect(body.x, body.centery - body.height // 8, body.width, body.height // 4)

    def set_volume(self, value):
        sound_settings['volume'] = max(0.0, min(1.0, round(value, 2)))
        self.on_volume(sound_settings['volume'])

    def handle_event(self, event):
        # returns 'close' when the player leaves the settings
        self.prepare(pygame.display.get_surface().get_size())
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.view == 'menu':
                return 'close'
            self.view = 'menu'
            return None

        if self.view == 'menu':
            choice = self.menus['menu'].handle_event(event)
            if choice == 'Key Binds':
                self.view = 'keys'
                self.menus['keys'].reset()
            elif choice == 'Volume':
                self.view = 'volume'
                self.menus['volume'].reset()
            elif choice == 'Back':
                return 'close'
        elif self.view == 'keys':
            if self.menus['keys'].handle_event(event) == 'Back':
                self.view = 'menu'
        elif self.view == 'volume':
            bar = self.bar_rect()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_a):
                    self.set_volume(sound_settings['volume'] - 0.05)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self.set_volume(sound_settings['volume'] + 0.05)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and bar.inflate(0, 40).collidepoint(event.pos):
                self.dragging = True
                self.set_volume((event.pos[0] - bar.left) / bar.width)
            elif event.type == pygame.MOUSEMOTION and self.dragging:
                self.set_volume((event.pos[0] - bar.left) / bar.width)
            elif event.type == pygame.MOUSEBUTTONUP:
                self.dragging = False
            if self.menus['volume'].handle_event(event) == 'Back':
                self.view = 'menu'
        return None

    def draw(self, screen, snapshot=None):
        self.prepare(screen.get_size())
        self.menus[self.view].draw(screen, snapshot)

    def draw_keys(self, screen, rect):
        row_h = rect.height / len(self.binds)
        font = make_font(sans_fonts, round(row_h * 0.5))
        for i, (action, key) in enumerate(self.binds):
            row = pygame.Rect(rect.x, round(rect.y + i * row_h), rect.width, round(row_h * 0.86))
            pygame.draw.rect(screen, '#E2C98F', row, border_radius=8)
            action_text = font.render(action, True, '#2A1A0A')
            key_text = font.render(key, True, '#2A1A0A')
            screen.blit(action_text, action_text.get_rect(midleft=(row.x + 14, row.centery)))
            screen.blit(key_text, key_text.get_rect(midright=(row.right - 14, row.centery)))

    def draw_volume(self, screen, rect):
        bar = self.bar_rect()
        volume_now = sound_settings['volume']
        pygame.draw.rect(screen, '#262626', bar, border_radius=bar.height // 2)
        fill = bar.copy()
        fill.width = max(bar.height, round(bar.width * volume_now))
        pygame.draw.rect(screen, '#B81414', fill, border_radius=bar.height // 2)
        pygame.draw.rect(screen, '#7A4A1E', bar, 2, border_radius=bar.height // 2)
        pygame.draw.circle(screen, '#F3E9D2', (bar.left + round(bar.width * volume_now), bar.centery), bar.height)
        pygame.draw.circle(screen, '#7A4A1E', (bar.left + round(bar.width * volume_now), bar.centery), bar.height, 2)
        font = make_font(sans_fonts, round(rect.height * 0.28))
        text = font.render(f'{round(volume_now * 100)}%   (Left / Right or drag)', True, '#2A1A0A')
        screen.blit(text, text.get_rect(midtop=(rect.centerx, bar.bottom + bar.height)))


# overworld toolbar
def draw_icon(name, size):
    # the three toolbar pictures drawn with shapes, a picture at ../images/ui/icon_<name>.png is used instead if there is one
    path = f'../images/ui/icon_{name}.png'
    if os.path.exists(path):
        return pygame.transform.smoothscale(pygame.image.load(path).convert_alpha(), (size, size))
    big = 256
    surf = pygame.Surface((big, big), pygame.SRCALPHA)
    ink = (15, 15, 15)
    gap = (150, 215, 240)  # the button colour, used to cut shapes out of the ink
    if name == 'menu':  # a house
        pygame.draw.polygon(surf, ink, [(128, 28), (240, 130), (210, 130), (210, 226), (46, 226), (46, 130), (16, 130)])
        pygame.draw.rect(surf, gap, (104, 150, 48, 76))
    elif name == 'inventory':  # a backpack
        pygame.draw.arc(surf, ink, (88, 14, 80, 80), 0, math.pi, 14)
        pygame.draw.rect(surf, ink, (40, 54, 176, 190), border_radius=48)
        pygame.draw.rect(surf, gap, (70, 118, 116, 14))
        pygame.draw.rect(surf, gap, (80, 152, 96, 64), border_radius=14)
    else:  # a compass
        pygame.draw.circle(surf, ink, (128, 128), 116, 16)
        pygame.draw.polygon(surf, ink, [(128, 46), (160, 128), (96, 128)])
        pygame.draw.polygon(surf, (130, 130, 130), [(128, 210), (160, 128), (96, 128)])
        pygame.draw.circle(surf, gap, (128, 128), 12)
    return pygame.transform.smoothscale(surf, (size, size))


class Toolbar:
    # three buttons in the top left corner: menu, inventory and map. Returns the name of the one clicked
    actions = [('menu', 'Menu (Esc)'), ('inventory', 'Inventory (I)'), ('map', 'Map (M)')]

    def __init__(self):
        h = window_height
        self.size = round(h * 0.065)
        self.gap = round(h * 0.012)
        self.margin = round(h * 0.02)
        self.rects = [pygame.Rect(self.margin + i * (self.size + self.gap), self.margin, self.size, self.size) for i in range(3)]
        self.icons = [draw_icon(name, round(self.size * 0.7)) for name, _ in self.actions]
        self.font = make_font(sans_fonts, round(h / 55))

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, (name, _) in zip(self.rects, self.actions):
                if rect.collidepoint(event.pos):
                    return name
        return None

    def draw(self, screen):
        mouse = pygame.mouse.get_pos()
        for rect, icon, (name, label) in zip(self.rects, self.icons, self.actions):
            hover = rect.collidepoint(mouse)
            pygame.draw.rect(screen, '#C9F1FF' if hover else '#96D7F0', rect, border_radius=round(self.size * 0.18))
            pygame.draw.rect(screen, '#FFFFFF' if hover else '#1B5E78', rect, 3, border_radius=round(self.size * 0.18))
            screen.blit(icon, icon.get_rect(center=rect.center))
            if hover:  # the name of the button, so the picture is never the only clue
                text = self.font.render(label, True, '#FFFFFF')
                tip = text.get_rect(midtop=(rect.centerx, rect.bottom + 6)).inflate(14, 8)
                pygame.draw.rect(screen, '#161616', tip, border_radius=6)
                screen.blit(text, text.get_rect(center=tip.center))


# map
marker_label = 'Town'  # the name shown in the key under the map for the place Aurelia marks, change it here if the story changes

def build_map_picture(tmx):
    # one picture of the whole level at the tiles' real size, made from the same layers the game draws
    picture = pygame.Surface((tmx.width * raw_tile_size, tmx.height * raw_tile_size))
    picture.fill(colours['black'])
    for name in ('Ground', 'Foreground'):
        try:
            layer = tmx.get_layer_by_name(name)
        except ValueError:
            continue
        for x, y, image in layer.tiles():
            picture.blit(image, (x * raw_tile_size, y * raw_tile_size))
    try:
        for obj in tmx.get_layer_by_name('Objects'):
            if getattr(obj, 'image', None):
                picture.blit(obj.image, (round(obj.x), round(obj.y)))
    except ValueError:
        pass
    return picture


def draw_marker(screen, tip, size):
    # a map pin whose point is at tip, used for the place Aurelia marks on the map
    x, y = tip
    head = (x, y - size * 1.0)
    pygame.draw.polygon(screen, '#FFFFFF', [(x, y + 3), (x - size * 0.62, y - size * 0.75), (x + size * 0.62, y - size * 0.75)])
    pygame.draw.circle(screen, '#FFFFFF', head, size * 0.72)
    pygame.draw.polygon(screen, '#2F6FDB', [(x, y), (x - size * 0.5, y - size * 0.72), (x + size * 0.5, y - size * 0.72)])
    pygame.draw.circle(screen, '#2F6FDB', head, size * 0.6)
    pygame.draw.circle(screen, '#FFFFFF', head, size * 0.22)


class MapScreen:
    # the whole level in one picture with the player's position, and the place Aurelia marks once she has marked it
    def __init__(self):
        self.picture = None
        self.destination = None        # where the marked place is on the picture (in unscaled pixels), None if the level has none
        self.show_destination = False
        self.player = (0, 0)      # where the player is on the picture (in unscaled pixels)
        self.menu = ButtonMenu('Map', ['Close'], 'pause')
        self.menu.body_draw = self.draw_map
        self.scaled = None
        self.scaled_for = None

    def set_map(self, picture, destination):
        self.picture = picture
        self.destination = destination
        self.scaled = None
        self.scaled_for = None

    def open(self, player_pos, show_destination):
        # player_pos is the player's position in the world (scaled pixels)
        self.player = (player_pos[0] / scale, player_pos[1] / scale)
        self.show_destination = show_destination and self.destination is not None
        self.menu.reset()

    def fit(self, size):
        w, h = size
        if self.picture is None:
            return (round(w * 0.3), round(h * 0.1))
        max_w, max_h = w * 0.62, h * 0.55
        factor = min(max_w / self.picture.get_width(), max_h / self.picture.get_height())
        return (round(self.picture.get_width() * factor), round(self.picture.get_height() * factor))

    def prepare(self, size):
        fit_w, fit_h = self.fit(size)
        self.menu.body_size = (fit_w, fit_h + round(size[1] * 0.06))  # the picture and a row for the key under it
        if self.picture is not None and self.scaled_for != (fit_w, fit_h):
            self.scaled = pygame.transform.smoothscale(self.picture, (fit_w, fit_h))
            self.scaled_for = (fit_w, fit_h)

    def handle_event(self, event):
        # returns 'close' when the player is finished with the map
        self.prepare(pygame.display.get_surface().get_size())
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_m):
            return 'close'
        if self.menu.handle_event(event) == 'Close':
            return 'close'
        return None

    def draw(self, screen, snapshot=None):
        self.prepare(screen.get_size())
        self.menu.draw(screen, snapshot)

    def draw_map(self, screen, rect):
        fit_w, fit_h = self.fit(screen.get_size())
        map_rect = pygame.Rect(rect.x, rect.y, fit_w, fit_h)
        if self.scaled is None:
            font = make_font(sans_fonts, round(rect.height * 0.3))
            text = font.render('No map loaded', True, '#2A1A0A')
            screen.blit(text, text.get_rect(center=rect.center))
            return
        screen.blit(self.scaled, map_rect)
        pygame.draw.rect(screen, '#8A5424', map_rect, 4)

        def to_screen(point):
            return (map_rect.x + point[0] / self.picture.get_width() * fit_w, map_rect.y + point[1] / self.picture.get_height() * fit_h)

        unit = max(8, round(fit_h * 0.035))
        if self.show_destination:
            draw_marker(screen, to_screen(self.destination), round(unit * 1.1))
        pulse = 1 + 0.25 * math.sin(pygame.time.get_ticks() / 250)
        spot = to_screen(self.player)
        pygame.draw.circle(screen, '#FFFFFF', spot, round(unit * 0.8 * pulse) + 3)
        pygame.draw.circle(screen, '#E00A0A', spot, round(unit * 0.8 * pulse))

        # the key under the picture
        font = make_font(sans_fonts, round(screen.get_height() / 50))
        y = map_rect.bottom + round(screen.get_height() * 0.03)
        x = map_rect.x + 6
        pygame.draw.circle(screen, '#FFFFFF', (x + 10, y), 11)
        pygame.draw.circle(screen, '#E00A0A', (x + 10, y), 8)
        text = font.render('You', True, '#2A1A0A')
        screen.blit(text, text.get_rect(midleft=(x + 30, y)))
        if self.show_destination:
            draw_marker(screen, (x + 30 + text.get_width() + 50, y + 16), 15)
            text2 = font.render(marker_label, True, '#2A1A0A')
            screen.blit(text2, text2.get_rect(midleft=(x + 30 + text.get_width() + 72, y)))
