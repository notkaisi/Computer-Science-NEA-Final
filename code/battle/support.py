#--support.py--
import settings
from os import walk
from os.path import join
import pygame 

def folder_importer(*path):
    surfs={}
    for folder_path, _, file_names in walk(join(*path)):
        for file_name in file_names:
            full_path = join(folder_path, file_name)
            # print('trying: ', full_path)

            try:
                surfs[file_name.split('.')[0]] = pygame.image.load(full_path).convert_alpha()
                # print('success')
            except Exception as e:
                # print('failed: ', file_name)
                print(e)
    return surfs

#audio
def audio_importer(*path):
    audio_dict={}
    for folder_path, _, file_names in walk(join(*path)):
        for file_name in file_names:
            audio_dict[file_name.split('.')[0]] = pygame.mixer.Sound(join(folder_path, file_name))
    return audio_dict

def tile_importer(cols, *path):
    attack_frames = {}
    for folder_path, _, file_names in walk(join(*path)):
        for file_name in file_names:
            full_path = join(folder_path, file_name)
            surf = pygame.image.load(full_path).convert_alpha()
            attack_frames[file_name.split('.')[0]] = []
            cutout_width = surf.get_width() / cols
            for col in range(cols):
                cutout_surf = pygame.Surface((cutout_width, surf.get_height()), pygame.SRCALPHA)
                cutout_rect = pygame.FRect(cutout_width * col,0,cutout_width,surf.get_height())
                cutout_surf.blit(surf, (0,0),cutout_rect)
                attack_frames[file_name.split('.')[0]].append(cutout_surf)
    return attack_frames

def remove_white_background(surf, tolerance=40):
    # makes the white background transparent. Only white connected to the image edge is removed,
    # so white inside the art (eyes, highlights) is kept
    surf = surf.convert_alpha()
    white = pygame.mask.from_threshold(surf, (255, 255, 255, 255), (tolerance, tolerance, tolerance, 255))
    background = pygame.mask.Mask(surf.get_size())
    w, h = surf.get_size()
    edge = [(x, 0) for x in range(w)] + [(x, h - 1) for x in range(w)] + [(0, y) for y in range(h)] + [(w - 1, y) for y in range(h)]
    for pos in edge:
        if white.get_at(pos) and not background.get_at(pos):
            background.draw(white.connected_component(pos), (0, 0))
    background.invert()
    return background.to_surface(setsurface=surf, unsetcolor=(0, 0, 0, 0))