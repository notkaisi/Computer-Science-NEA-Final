#--enemy.py--
from settings import *
from random import sample

class Attributes:
    def get_data(self, name):
        data = party_data.get(name) or enemy_data.get(name)
        if data is None:
            raise KeyError(f"No data found for '{name}' in party_data or enemy_data")
        self.element = data['element']
        self.level = get_level(party_xp[name]) if name in party_data else 1  # only the party levels up
        growth = growth_data.get(name, {})  # enemies have no growth, so their stats stay as written
        gained = self.level - 1
        self._health = self.max_health = data['health'] + growth.get('health', 0) * gained
        self._mana = self.max_mana = data.get('mana', 0) + growth.get('mana', 0) * gained  # only the party spends mana, so enemies have none
        self.atk = data.get('atk', 15) + growth.get('atk', 0) * gained  # default 15 if not specified
        self.spd = data.get('spd', 10) + growth.get('spd', 0) * gained        #self.abilities = sample(list(abilities_data.keys()), 4) this was for random skills
        self.abilities = data.get('skills', sample(list(abilities_data.keys()), 4))
        self.name = name
        print(self.name, self.element, self.abilities, self._health)

    @property
    def health(self):
        return self._health

    @health.setter
    def health(self, value):
        self._health = min(self.max_health, max(0, value))

    @property
    def mana(self):
        return self._mana

    @mana.setter
    def mana(self, value):
        self._mana = min(self.max_mana, max(0, value))

class Player(pygame.sprite.Sprite, Attributes):
    def __init__(self, name, surf):
        super().__init__()
        self.image=surf
        self.rect=self.image.get_rect(bottomleft = (0, battle_height))
        self.get_data(name)

    def __repr__(self):
        return f'{self.name}:{self.health}/{self.max_health}'

class Enemy(pygame.sprite.Sprite, Attributes):
    def __init__(self, name, surf, groups):
        super().__init__(groups)
        self.image=surf
        self.rect=self.image.get_rect(center = (battle_width/2, battle_height/2))

        self.get_data(name)
        