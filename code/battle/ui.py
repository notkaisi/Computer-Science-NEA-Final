# ui.py
from settings import *
from battle.enemy import Attributes

class UI:
    def __init__(self, player, player_chars, simple_surfs, get_input, inventory):
        self.screen = pygame.display.get_surface()
        self.font = pygame.font.Font(None, 30)
        self.left = battle_width/2-240
        self.top = battle_height/2+90
        self.player = player
        self.inventory = inventory
        self.simple_surfs = simple_surfs
        self.get_input = get_input
        self.player_chars = player_chars

        self.general_index={'col':0,'row':0}
        self.focus_arrow=None


        # menu state
        self.general_options=['Attack', 'Skill', 'Items', 'Escape']
        self.general_index={'col':0,'row':0}
        self.attack_index={'col':0,'row':0}
        self.state='General'
        self.rows, self.cols = 2,2
        self.skill_index={'col':0,'row':0}

        # items state
        self.item_index = 0
        self.item_target_index = 0
        self.selected_item = None

        # character switcher
        self.switch_index = 0
        self.available_chars = []

        # mouse
        self.to_canvas = lambda pos: pos  # the battle replaces this with a function that turns a window position into a canvas position
        self.last_mouse = None

        # input help how do i do switching I ENDED HERE!!
    def input(self):
        keys=pygame.key.get_just_pressed()
        if self.state=='General':
            if self.focus_arrow is None:
                if keys[pygame.K_RIGHT]:
                    if self.general_index['row']==0:
                        if self.general_index['col']==0:
                            self.general_index['col']=1
                        else:
                            self.focus_arrow='right'
                    else:
                        if self.general_index['col']==0:
                            self.general_index['col']=1
                        else:
                            self.focus_arrow='right'

                elif keys[pygame.K_LEFT]:
                    if self.general_index['row']==0:
                        if self.general_index['col']==1:
                            self.general_index['col']=0
                        else:
                            self.focus_arrow='left'
                    else:
                        if self.general_index['col']==1:
                            self.general_index['col']=0
                        else:
                            self.focus_arrow='left'

                elif keys[pygame.K_DOWN]:
                    self.general_index['row']=1

                elif keys[pygame.K_UP]:
                    self.general_index['row']=0

            elif self.focus_arrow=='right':
                if keys[pygame.K_RIGHT]:
                    self.focus_arrow='left'
                elif keys[pygame.K_LEFT]:
                    self.general_index={'col':1,'row':0}
                    self.focus_arrow=None
                elif keys[pygame.K_UP]:
                    self.general_index={'col':1,'row':0}
                    self.focus_arrow=None
                elif keys[pygame.K_DOWN]:
                    self.general_index={'col':1,'row':1}
                    self.focus_arrow=None

            elif self.focus_arrow=='left':
                if keys[pygame.K_RIGHT]:
                    self.general_index={'col':0,'row':0}
                    self.focus_arrow=None
                elif keys[pygame.K_LEFT]:
                    self.focus_arrow='right'
                elif keys[pygame.K_UP]:
                    self.general_index={'col':0,'row':0}
                    self.focus_arrow=None
                elif keys[pygame.K_DOWN]:
                    self.general_index={'col':0,'row':1}
                    self.focus_arrow=None

            if keys[pygame.K_SPACE]:
                if self.focus_arrow=='right':
                    self.switch_character(1)
                elif self.focus_arrow=='left':
                    self.switch_character(-1)
                else:
                    self.choose_general(self.general_options[self.general_index['col']+self.general_index['row']*2])


        elif self.state=='Attack':
            self.attack_index['row']=(self.attack_index['row']+int(keys[pygame.K_DOWN])-int(keys[pygame.K_UP]))%self.rows
            self.attack_index['col']=(self.attack_index['col']+int(keys[pygame.K_RIGHT])-int(keys[pygame.K_LEFT]))%self.cols
            if keys[pygame.K_SPACE]:
                attack=self.player.abilities[self.attack_index['col']+self.attack_index['row']*2]
                self.get_input(self.state, attack)
                self.state='General'

        elif self.state=='Switch':
            if self.available_chars:
                self.switch_index=(self.switch_index+int(keys[pygame.K_DOWN])-int(keys[pygame.K_UP]))%len(self.available_chars)

                if keys[pygame.K_SPACE]:
                    self.get_input(self.state, self.available_chars[self.switch_index])
                    self.state='General'
                
        elif self.state == 'Skill':
            self.skill_index['row'] = (self.skill_index['row'] + int(keys[pygame.K_DOWN]) - int(keys[pygame.K_UP])) % self.rows
            self.skill_index['col'] = (self.skill_index['col'] + int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT])) % self.cols
            if keys[pygame.K_SPACE]:
                self.use_skill(self.skill_index['col'] + self.skill_index['row'] * 2)

        elif self.state=='Items':
            items=self.inventory['items']
            if items and self.selected_item is None:
                self.item_index=(self.item_index+int(keys[pygame.K_DOWN])-int(keys[pygame.K_UP]))%len(items)
                if keys[pygame.K_SPACE]:
                    self.pick_item(self.item_index)
            elif self.selected_item is not None:
                targets=self.item_targets()
                if targets:
                    self.item_target_index=(self.item_target_index+int(keys[pygame.K_DOWN])-int(keys[pygame.K_UP]))%len(targets)
                    if keys[pygame.K_SPACE]:
                        self.use_item_on(self.item_target_index)
                else:
                    self.selected_item=None  # nobody can use this item right now

        elif self.state=='Escape':
            self.get_input('Escape')
            self.state='General'

        if keys[pygame.K_ESCAPE]:
            self.go_back()

    def go_back(self):
        # Esc and the right mouse button both return to the first menu
        self.state='General'
        self.general_index={'col':0,'row':0}
        self.attack_index={'col':0,'row':0}
        self.switch_index=0
        self.skill_index={'col':0,'row':0}
        self.selected_item=None
        self.item_index=0

    def choose_general(self, option):
        if option=='Attack':
            self.get_input('Attack')
        else:
            self.state=option

    def switch_character(self, direction):
        # 1 = the next living party member, -1 = the previous one. Switching is a free action
        if self.available_chars:
            self.switch_index=(self.switch_index+direction)%len(self.available_chars)
            self.get_input('Switch',self.available_chars[self.switch_index])
        self.focus_arrow=None

    def use_skill(self, i):
        # only acts if the slot exists, the mana is there and the skill is unlocked
        if i < len(self.player.abilities):
            skill = self.player.abilities[i]
            if abilities_data[skill]['cost'] <= self.player.mana and self.player.level >= abilities_data[skill]['level_required']:
                self.get_input('Skill', skill)
                self.state = 'General'

    def pick_item(self, i):
        self.item_index=i
        self.selected_item=self.inventory['items'][i]['name']
        self.item_target_index=0

    def use_item_on(self, i):
        self.get_input('Item',(self.selected_item,self.item_targets()[i]))
        self.selected_item=None
        self.item_index=0
        self.state='General'

    def menu_rect(self):
        return pygame.Rect(self.left+40,self.top+60,400,200)  # the same box quad_select and draw_items draw

    def cell_rect(self, col, row):
        # one quarter of the menu box
        box=self.menu_rect()
        return pygame.Rect(box.left+col*box.width//self.cols,box.top+row*box.height//self.rows,box.width//self.cols,box.height//self.rows)

    def mouse_input(self):
        # moving the mouse over an option selects it, a left click chooses it and a right click goes back
        buttons=pygame.mouse.get_just_pressed()
        pos=self.to_canvas(pygame.mouse.get_pos())
        moved=pos!=self.last_mouse
        self.last_mouse=pos
        clicked=buttons[0]

        if buttons[2]:
            self.go_back()
            return
        if not (moved or clicked):
            return

        box=self.menu_rect()
        if self.state=='General':
            left_arrow=pygame.Rect(box.left-50,box.centery-26,40,52)
            right_arrow=pygame.Rect(box.right+10,box.centery-26,40,52)
            if left_arrow.collidepoint(pos):
                self.focus_arrow='left'
                if clicked:
                    self.switch_character(-1)
                    self.focus_arrow='left'
            elif right_arrow.collidepoint(pos):
                self.focus_arrow='right'
                if clicked:
                    self.switch_character(1)
                    self.focus_arrow='right'
            else:
                for i,option in enumerate(self.general_options):
                    if self.cell_rect(i%2,i//2).collidepoint(pos):
                        self.general_index={'col':i%2,'row':i//2}
                        self.focus_arrow=None
                        if clicked:
                            self.choose_general(option)

        elif self.state=='Skill':
            for i in range(len(self.player.abilities)):
                if self.cell_rect(i%2,i//2).collidepoint(pos):
                    self.skill_index={'col':i%2,'row':i//2}
                    if clicked:
                        self.use_skill(i)

        elif self.state=='Items':
            choosing_item=self.selected_item is None
            rows=self.inventory['items'] if choosing_item else self.item_targets()
            for i in range(len(rows)):
                row_rect=pygame.Rect(box.left+10,box.top+13+i*35,box.width-20,35)  # the text of row i is drawn at box.top+20+i*35
                if box.collidepoint(pos) and row_rect.collidepoint(pos):
                    if choosing_item:
                        self.item_index=i
                        if clicked:
                            self.pick_item(i)
                    else:
                        self.item_target_index=i
                        if clicked:
                            self.use_item_on(i)
                    break

    def item_targets(self):
        # revival items can only target fallen members, everything else only living ones
        if item_data[self.selected_item]['effect']=='revival':
            return [char for char in self.player_chars if char.health<=0]
        return [char for char in self.player_chars if char.health>0]

    def draw_items(self):
        rect=pygame.Rect(self.left+40,self.top+60,400,200)
        pygame.draw.rect(self.screen,colours['white'],rect,0,4)
        pygame.draw.rect(self.screen,colours['gray'],rect,5,4)

        items=self.inventory['items']
        if not items:
            surf=self.font.render('No items',True,colours['gray'])
            self.screen.blit(surf,surf.get_rect(center=rect.center))
        elif self.selected_item is None:
            for i,item in enumerate(items):
                colour=colours['black'] if i==self.item_index else colours['gray']
                surf=self.font.render(f"{item['name']}  x{item['quantity']}",True,colour)
                self.screen.blit(surf,(rect.left+25,rect.top+20+i*35))
        else:
            for i,char in enumerate(self.item_targets()):
                colour=colours['black'] if i==self.item_target_index else colours['gray']
                if item_data[self.selected_item]['effect']=='mana':
                    text=f"{char.name}  MP {int(char.mana)}/{char.max_mana}"
                else:
                    text=f"{char.name}  {int(char.health)}/{char.max_health}"
                surf=self.font.render(text,True,colour)
                self.screen.blit(surf,(rect.left+25,rect.top+20+i*35))

    def quad_select(self,index,options,show_cost=False):
        rect=pygame.Rect(self.left+40,self.top+60,400,200)
        pygame.draw.rect(self.screen,colours['white'],rect,0,4)
        pygame.draw.rect(self.screen,colours['gray'],rect,5,4)

        for col in range(self.cols):
            for row in range(self.rows):
                i=col+2*row
                if i>=len(options):
                    continue

                x=rect.left+rect.width/(self.cols*2)+(rect.width/self.cols)*col
                y=rect.top+rect.height/(self.rows*2)+(rect.height/self.rows)*row

                colour=colours['black'] if col==index['col'] and row==index['row'] else colours['gray']
                label=options[i]
                if show_cost:
                    cost=abilities_data[options[i]]['cost']
                    required=abilities_data[options[i]]['level_required']
                    detail=f"{cost} MP"
                    if self.player.level<required:  # not unlocked yet, so the level needed is shown instead of the cost
                        detail=f"Lv {required}"
                    if self.player.level<required or cost>self.player.mana:  # locked or too expensive, so it is shown in red
                        colour=colours['red'] if col==index['col'] and row==index['row'] else (217,160,160)
                text_surf=self.font.render(label,True,colour)
                if text_surf.get_width()>rect.width/self.cols-10:  # a long name is shrunk to stay inside its half of the box
                    text_surf=pygame.transform.smoothscale_by(text_surf,(rect.width/self.cols-10)/text_surf.get_width())
                if show_cost:  # skill name above, cost or level needed below
                    self.screen.blit(text_surf,text_surf.get_rect(center=(x,y-14)))
                    detail_surf=self.font.render(detail,True,colour)
                    self.screen.blit(detail_surf,detail_surf.get_rect(center=(x,y+14)))
                else:
                    self.screen.blit(text_surf,text_surf.get_rect(center=(x,y)))

    def update(self):
        self.available_chars=[char for char in self.player_chars if char != self.player and char.health>0]
        self.input()
        self.mouse_input()

    def switch(self):
        # bg
        rect=pygame.FRect(self.left+40, self.top-140, 400, 400)
        pygame.draw.rect(self.screen, colours['beige'],rect,0,4)
        pygame.draw.rect(self.screen, colours['brown'],rect,5,4)

        # menu
        v_offset=0 if self.switch_index < self.visible_chars else -(self.switch_index-self.visible_chars+1)*rect.height/self.visible_chars
        for i in range(len(self.available_chars)):
            x=rect.centerx
            y=rect.top+rect.height/(self.visible_chars*2)+rect.height/self.visible_chars*i+v_offset #splits the menu into 4 rectangles and finds the center
            colour=colours['black'] if i == self.switch_index else colours['gray']
            name=self.available_chars[i].name

            simple_surf=self.simple_surfs[name]
            simple_rect=simple_surf.get_frect(center=(x-100,y))

            text_surf=self.font.render(name, True, colour)
            text_rect=text_surf.get_frect(midleft = (x,y))
            if rect.collidepoint(text_rect.center): 
                self.screen.blit(text_surf, text_rect)
                self.screen.blit(simple_surf, simple_rect)

    def draw_character_switcher(self):
        box = pygame.Rect(self.left + 40, self.top + 60, 400, 200)  # same rect as quad_select

        # name tab sitting on the top edge of the menu box
        name_surf = self.font.render(self.player.name, True, colours['black'])
        tab = pygame.Rect(box.left + 20, box.top - 34, name_surf.get_width() + 40, 40)
        pygame.draw.rect(self.screen, colours['white'], tab, 0, 4)
        pygame.draw.rect(self.screen, colours['gray'], tab, 5, 4)
        self.screen.blit(name_surf, name_surf.get_rect(center=(tab.centerx, tab.centery - 3)))

        # arrows either side of the box
        cy = box.centery
        left_points = [(box.left - 45, cy), (box.left - 15, cy - 22), (box.left - 15, cy + 22)]
        right_points = [(box.right + 45, cy), (box.right + 15, cy - 22), (box.right + 15, cy + 22)]
        left_colour=colours['black'] if self.focus_arrow=='left' else colours['gray']
        right_colour=colours['black'] if self.focus_arrow=='right' else colours['gray']
        pygame.draw.polygon(self.screen,left_colour,left_points)
        pygame.draw.polygon(self.screen,right_colour,right_points)


    def stats(self):
        for char in self.player_chars:
            # bg, in the same corner as the character: above them at the bottom, below them at the top
            rect = pygame.FRect(0, 0, 256, 96)
            if char.rect.centerx < battle_width/2:
                rect.left = char.rect.left
            else:
                rect.right = char.rect.right
            if char.rect.centery > battle_height/2:
                rect.bottom = char.rect.top
            else:
                rect.top = char.rect.bottom
            fill = colours['pink'] if char == self.player else colours['beige']
            pygame.draw.rect(self.screen, fill,rect,0,4)
            pygame.draw.rect(self.screen, colours['brown'],rect,5,4)

            # data
            name_surf=self.font.render(char.name, True, colours['black'])
            name_rect=name_surf.get_frect(topleft=rect.topleft+pygame.Vector2(rect.width*0.05, 12))
            self.screen.blit(name_surf, name_rect)

            # level
            level_surf=self.font.render(f"Lv {char.level}", True, colours['black'])
            self.screen.blit(level_surf, level_surf.get_frect(topright=rect.topright+pygame.Vector2(-rect.width*0.05, 12)))

            # health bar
            health_rect=pygame.FRect(name_rect.left, name_rect.bottom+10, rect.width*0.9, 20)
            pygame.draw.rect(self.screen, colours['beige'], health_rect)
            self.draw_bar(health_rect, char.health, char.max_health)

            # mana bar
            mana_rect=pygame.FRect(health_rect.left, health_rect.bottom+8, rect.width*0.9, 14)
            pygame.draw.rect(self.screen, colours['beige'], mana_rect)
            if char.max_mana > 0:
                self.draw_bar(mana_rect, char.mana, char.max_mana, colours['blue'])

    def draw_bar(self, rect, value, max_value, colour=colours['red']):
        ratio=rect.width/max_value
        progress_rect=pygame.FRect(rect.topleft,(value*ratio,rect.height))
        pygame.draw.rect(self.screen, colour, progress_rect)

    def draw(self, show_menu=True):
        if show_menu:
            self.draw_character_switcher()
            match self.state:
                case 'General': self.quad_select(self.general_index,self.general_options)
                case 'Attack': self.quad_select(self.attack_index,self.player.abilities)
                case 'Skill': self.quad_select(self.skill_index,self.player.abilities,show_cost=True)
                case 'Items': self.draw_items()
        self.stats()



class OpponentUI:
    def __init__(self, enemy):
        self.screen=pygame.display.get_surface()
        self.enemy=enemy
        self.font=pygame.font.Font(None, 30)

    def draw(self):
        # bg
        rect=pygame.FRect((0,0), (500,100)).move_to(midtop=(battle_width//2, 0))
        pygame.draw.rect(self.screen, colours['beige'],rect,0,4)
        pygame.draw.rect(self.screen, colours['brown'],rect,5,4)

        name_surf=self.font.render(self.enemy.name, True, colours['black'])
        name_rect=name_surf.get_frect(topleft=rect.topleft+pygame.Vector2(rect.width*0.05, 12))
        self.screen.blit(name_surf, name_rect)

        # health bar
        health_rect=pygame.FRect(name_rect.left, name_rect.bottom+10, rect.width*0.9, 20)
        ratio=health_rect.width/self.enemy.max_health
        progress_rect=pygame.FRect(health_rect.topleft,(self.enemy.health*ratio,health_rect.height))
        pygame.draw.rect(self.screen, colours['beige'], health_rect)
        pygame.draw.rect(self.screen, colours['red'], progress_rect)