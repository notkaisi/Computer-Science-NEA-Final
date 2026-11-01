from settings import *

class Sprite(pygame.sprite.Sprite):
    def __init__(self, pos, surf, groups, ground=True):
        super().__init__(groups)
        self.image = surf
        self.rect = self.image.get_frect(topleft=pos)
        if ground:
            self.ground = True

class Collision_sprite(pygame.sprite.Sprite):
    def __init__(self, pos, surf, groups):
        super().__init__(groups)
        self.image = surf
        self.rect = self.image.get_frect(topleft = pos)

class NPC(pygame.sprite.Sprite):
    def __init__(self, pos, surf, groups, name):
        super().__init__(groups)
        self.image = surf
        self.rect = self.image.get_frect(topleft = pos)
        self.name = name

class OverworldEnemy(pygame.sprite.Sprite):
    def __init__(self, pos, surf, groups, name):
        super().__init__(groups)
        self.image = surf
        self.rect = self.image.get_frect(topleft = pos)
        self.name = name

# following party members
trail_step = max(2, tile_size // 16)                    # the leader adds a point to their trail each time they have walked this many pixels
follow_gap = round(tile_size * 0.9)                     # distance in pixels between one party member and the next
follow_points = max(1, round(follow_gap / trail_step))  # the same distance counted in trail points
trail_limit = follow_points * 4 + 20                    # enough trail for the biggest possible party

def load_walk_frames(name):
    # the walking pictures of a character, as frames['U'], frames['D'], frames['L'] and frames['R'] (named U0.png, U1.png and so on)
    # a direction with no pictures uses the first picture that exists, so a character with only one picture still works
    folder = f'../images/{name}'
    spare = next((f'{folder}/{file}.png' for file in ('D0', 'L0', 'R0', 'U0') if os.path.exists(f'{folder}/{file}.png')), None)
    if spare is None:
        raise FileNotFoundError(f"No walking pictures for '{name}', put at least D0.png or L0.png in {folder}")
    frames = {}
    for direction in 'UDLR':
        paths = [f'{folder}/{direction}{i}.png' for i in range(3) if os.path.exists(f'{folder}/{direction}{i}.png')] or [spare]
        frames[direction] = [pygame.transform.scale_by(pygame.image.load(path).convert_alpha(), player_scale) for path in paths]
    return frames

class Follower(pygame.sprite.Sprite):
    # a party member that walks along the path the leader has taken, the way party members follow in Omori
    def __init__(self, pos, name, groups, trail):
        super().__init__(groups)
        self.name = name
        self.trail = trail  # the list of points the leader has walked through, newest last
        self.frames = load_walk_frames(name)
        self.facing = 'D'
        self.frame_index = 0
        self.animation_timer = 0
        self.speed = tile_size * 6  # faster than the leader (tile_size * 4) so a follower can always catch up
        self.image = self.frames[self.facing][0]
        self.rect = self.image.get_frect(center=pos)

    def update(self, dt):
        if self.name not in active_party:
            self.kill()
            return
        if not self.trail:
            return
        # each party member stands follow_points further back along the trail than the one in front
        back = active_party.index(self.name) * follow_points
        target = pygame.Vector2(self.trail[-back] if len(self.trail) >= back else self.trail[0])

        # walk towards that point, never further than it
        offset = target - pygame.Vector2(self.rect.center)
        moved = pygame.Vector2()
        if offset.length() > 0:
            moved = offset.normalize() * min(offset.length(), self.speed * dt)
            self.rect.center += moved

        # face the way it is walking, and animate only while walking
        if moved.length() > 0.01:
            # like the leader, left and right win on a diagonal, so only a mostly vertical walk faces up or down
            if abs(moved.x) > abs(moved.y) * 0.5:
                self.facing = 'R' if moved.x > 0 else 'L'
            else:
                self.facing = 'D' if moved.y > 0 else 'U'
            self.animation_timer += dt
            if self.animation_timer >= 0.15:
                self.animation_timer = 0
                self.frame_index += 1
        else:
            self.frame_index = 0
        images = self.frames[self.facing]
        self.image = images[self.frame_index % len(images)]