# inventory_ui.py 
from settings import *

class InventoryUI:
    def __init__(self, inventory):
        self.inventory = inventory
        self.font = pygame.font.Font('../data/fonts/PixelOperator.ttf', round(window_height / 24))
        self.font_small = pygame.font.Font('../data/fonts/PixelOperator.ttf', round(window_height / 34))
        self.tab = 'items'
        self.index = 0

        self.box_rect = pygame.Rect(100, 100, window_width - 200, window_height - 200)
        self.tab_height = self.font.get_linesize() + 24
        self.tabs = ['items', 'gear']

    def switch_tab(self, direction):
        current = self.tabs.index(self.tab)
        self.tab = self.tabs[(current + direction) % len(self.tabs)]
        self.index = 0

    def move_selection(self, direction):
        items = self.inventory[self.tab]
        if items:
            self.index = (self.index + direction) % len(items)
        else:
            self.index = 0

    def tab_rects(self):
        tab_width = self.box_rect.width // len(self.tabs)
        return [pygame.Rect(self.box_rect.x + i * tab_width, self.box_rect.y, tab_width, self.tab_height) for i in range(len(self.tabs))]

    def item_rects(self):
        # one rectangle for every item in the current tab
        list_start_y = self.box_rect.y + self.tab_height + 20
        item_height = self.font.get_linesize() + 20
        return [pygame.Rect(self.box_rect.x + 10, list_start_y + i * item_height, self.box_rect.width - 20, item_height - 4) for i in range(len(self.inventory[self.tab]))]

    def handle_mouse(self, event):
        # moving over an item selects it, clicking a tab opens it and a right click closes the inventory
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            return 'close'
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for tab, rect in zip(self.tabs, self.tab_rects()):
                if rect.collidepoint(event.pos) and tab != self.tab:
                    self.tab = tab
                    self.index = 0
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            for i, rect in enumerate(self.item_rects()):
                if rect.collidepoint(event.pos):
                    self.index = i
        return None

    def draw(self, screen):
        pygame.draw.rect(screen, colours['beige'], self.box_rect, border_radius=10)
        pygame.draw.rect(screen, colours['brown'], self.box_rect, 2, border_radius=10)

        # tabs
        tab_width = self.box_rect.width // len(self.tabs)
        for i, tab in enumerate(self.tabs):
            tab_rect = pygame.Rect(self.box_rect.x + i * tab_width, self.box_rect.y, tab_width, self.tab_height)
            colour = colours['pink'] if tab == self.tab else colours['beige']
            pygame.draw.rect(screen, colour, tab_rect, border_radius=4)
            pygame.draw.rect(screen, colours['brown'], tab_rect, 2, border_radius=4)
            label = self.font.render(tab.capitalize(), True, colours['brown'])
            label_rect = label.get_rect(center=tab_rect.center)
            screen.blit(label, label_rect)

        # item list
        items = self.inventory[self.tab]
        list_start_y = self.box_rect.y + self.tab_height + 20
        item_height = self.font.get_linesize() + 20

        if not items:
            empty = self.font_small.render('Nothing here..', True, colours['brown'])
            screen.blit(empty, (self.box_rect.x + 20, list_start_y))
        else:
            for i, item in enumerate(items):
                item_rect = pygame.Rect(
                    self.box_rect.x + 10,
                    list_start_y + i * item_height,
                    self.box_rect.width - 20,
                    item_height - 4
                )
                if i == self.index:
                    pygame.draw.rect(screen, colours['white'], item_rect, border_radius=4)
                    pygame.draw.rect(screen, colours['brown'], item_rect, 2, border_radius=4)

                name_surf = self.font.render(item['name'], True, colours['brown'])
                screen.blit(name_surf, name_surf.get_rect(midleft=(item_rect.x + 16, item_rect.centery)))

                qty_surf = self.font_small.render(f"x{item['quantity']}", True, colours['brown'])
                screen.blit(qty_surf, qty_surf.get_rect(midright=(item_rect.right - 16, item_rect.centery)))

                if i == self.index:
                    desc = item_data[item['name']]['description']
                    desc_surf = self.font_small.render(desc, True, colours['brown'])
                    desc_height = self.font_small.get_linesize() + 32
                    desc_rect = pygame.Rect(self.box_rect.x + 10, self.box_rect.bottom - desc_height - 10, self.box_rect.width - 20, desc_height)
                    pygame.draw.rect(screen, colours['white'], desc_rect, border_radius=4)
                    pygame.draw.rect(screen, colours['brown'], desc_rect, 2, border_radius=4)
                    screen.blit(desc_surf, desc_surf.get_rect(midleft=(desc_rect.x + 16, desc_rect.centery)))