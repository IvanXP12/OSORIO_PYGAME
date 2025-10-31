import pygame
import random
import os
import time
import json

# --- Initialize ---
pygame.init()
pygame.mixer.init()

# Screen
WIDTH, HEIGHT = 800, 600
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Flip Memory Puzzle Game")

# Colors & fonts
WHITE = (255,255,255)
BLACK = (0,0,0)
GRAY = (200,200,200)
GREEN = (0,255,0)
BLUE = (50,150,200)
DARK_BLUE = (30,100,180)
CONFETTI_COLORS = [(255,0,0),(0,255,0),(0,0,255),(255,255,0),(255,0,255),(0,255,255)]

FONT = pygame.font.SysFont(None, 36)
SMALL_FONT = pygame.font.SysFont(None, 24)

# Global variables
CARD_SIZE = 100
PADDING = 16
TOP_MARGIN = 140
FPS = 60
ANIMATION_SPEED = 20
CONFETTI_COUNT = 100
IMAGE_FOLDER = "images"
LEADERBOARD_FILE = "leaderboard.json"

# Toggle for classic flip-memory puzzle look (minimal UI, no shadows/panel)
SIMPLE_MODE = True

# Difficulty progression
DIFFICULTIES = [
    (4, 4, "Easy"),    # Level 1
    (6, 6, "Medium"),  # Level 2  
    (8, 8, "Hard")     # Level 3
]

# --- Check images folder ---
if not os.path.exists(IMAGE_FOLDER):
    os.makedirs(IMAGE_FOLDER)
    print(f"Created '{IMAGE_FOLDER}' folder. Please add your card images there.")

# Load images
image_files = [f for f in os.listdir(IMAGE_FOLDER) if f.endswith((".png", ".jpg", ".jpeg"))]
if len(image_files) == 0:
    # Create placeholder images if none exist
    print("No images found in the images folder! Creating placeholder images...")
    def create_placeholder_images():
        """Create simple colored placeholder images if no images are found"""
        colors = [(255,0,0), (0,255,0), (0,0,255), (255,255,0), (255,0,255), (0,255,255),
                  (128,0,0), (0,128,0), (0,0,128), (128,128,0), (128,0,128), (0,128,128)]
        
        for i, color in enumerate(colors):
            surf = pygame.Surface((200, 200))
            surf.fill(color)
            # Add a number to identify the card
            font = pygame.font.SysFont('Arial', 80)
            text = font.render(str(i+1), True, WHITE)
            text_rect = text.get_rect(center=(100, 100))
            surf.blit(text, text_rect)
            pygame.image.save(surf, os.path.join(IMAGE_FOLDER, f"card_{i+1}.png"))
        
        # Reload image files
        global image_files
        image_files = [f for f in os.listdir(IMAGE_FOLDER) if f.endswith((".png", ".jpg", ".jpeg"))]
    
    create_placeholder_images()
# --- Background image (nostalgic nature style) ---
# Try to load a background image from the images folder. If none exists, we'll generate a
# sepia / vignette style background with subtle grain to give a nostalgic nature-photo feel.
BACKGROUND_IMAGE = None
# Prefer a file named background.jpeg/png/jpg (including background.jpeg) as the main background
for name in ("background.jpeg", "background.jpg", "background.png", "bg.jpg", "bg.png"):
    p = os.path.join(IMAGE_FOLDER, name)
    if os.path.exists(p):
        try:
            BACKGROUND_IMAGE = pygame.image.load(p).convert()
            break
        except Exception:
            BACKGROUND_IMAGE = None
            break

def make_vintage_background(size):
    w, h = size
    surf = pygame.Surface((w, h)).convert()
    # base: warm vertical gradient
    for i in range(h):
        t = i / max(1, h - 1)
        r = int(210 - 50 * t)
        g = int(180 - 60 * t)
        b = int(150 - 70 * t)
        pygame.draw.line(surf, (r, g, b), (0, i), (w, i))
    # vignette
    vign = pygame.Surface((w, h), pygame.SRCALPHA)
    max_r = max(w, h)
    for i in range(0, max_r//2, 8):
        alpha = int(180 * (i / (max_r//2)))
        pygame.draw.circle(vign, (0, 0, 0, alpha), (w//2, h//2), max_r//2 - i)
    surf.blit(vign, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
    # light sepia overlay
    film = pygame.Surface((w, h), pygame.SRCALPHA)
    film.fill((30, 18, 6, 28))
    surf.blit(film, (0, 0))
    # subtle grain
    import random as _rand
    grain = pygame.Surface((w, h), pygame.SRCALPHA)
    for _ in range((w*h)//500):
        x = _rand.randrange(0, w)
        y = _rand.randrange(0, h)
        c = _rand.choice([(255,255,255,8),(0,0,0,8)])
        grain.fill(c, rect=pygame.Rect(x, y, 1, 1))
    surf.blit(grain, (0,0))
    return surf

_CACHED_BG = None
def get_background_surface():
    global _CACHED_BG
    if _CACHED_BG is not None:
        return _CACHED_BG
    if BACKGROUND_IMAGE:
        try:
            bg = pygame.transform.smoothscale(BACKGROUND_IMAGE, (WIDTH, HEIGHT))
        except Exception:
            bg = pygame.Surface((WIDTH, HEIGHT))
            bg.fill((180,160,140))
        tint = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        tint.fill((24, 14, 6, 36))
        bg.blit(tint, (0,0), special_flags=pygame.BLEND_RGBA_ADD)
        _CACHED_BG = bg
    else:
        _CACHED_BG = make_vintage_background((WIDTH, HEIGHT))
    return _CACHED_BG

# --- UI helpers ---
def draw_panel(rect, alpha=180):
    if SIMPLE_MODE:
        return
    panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    panel.fill((10,10,10,alpha))
    SCREEN.blit(panel, (rect.x, rect.y))

def draw_card_shadow(card_rect):
    if SIMPLE_MODE:
        return
    # draw a soft shadow under a card
    shadow = pygame.Surface((card_rect.width+8, card_rect.height+8), pygame.SRCALPHA)
    # gradient-ish single color for simplicity
    shadow.fill((0,0,0,80))
    SCREEN.blit(shadow, (card_rect.x+4, card_rect.y+6))

# --- Helpers & Sounds ---
def load_image_fit(path, target_size, fill_color=None):
    """Load an image, scale it to fit inside target_size (preserve aspect ratio), and
    return a surface exactly target_size x target_size with the image centered.
    If fill_color is provided it will be used to fill the background, otherwise transparent.
    """
    img = pygame.image.load(path).convert_alpha()
    iw, ih = img.get_size()
    tw = th = target_size
    # compute scale preserving aspect
    scale = min(tw / iw, th / ih)
    new_w = max(1, int(iw * scale))
    new_h = max(1, int(ih * scale))
    img = pygame.transform.smoothscale(img, (new_w, new_h))
    surf = pygame.Surface((tw, th), pygame.SRCALPHA)
    if fill_color is not None:
        surf.fill(fill_color)
    # center
    x = (tw - new_w) // 2
    y = (th - new_h) // 2
    surf.blit(img, (x, y))
    return surf

# --- Sounds ---
def load_sound(path):
    if os.path.exists(path):
        return pygame.mixer.Sound(path)
    return None

flip_sound = load_sound("sounds/flip.wav")
match_sound = load_sound("sounds/match.wav")
win_sound = load_sound("sounds/win.wav")
level_sound = load_sound("sounds/level_up.wav")

# --- Leaderboard ---
def load_leaderboard():
    if os.path.exists(LEADERBOARD_FILE):
        with open(LEADERBOARD_FILE,"r") as f:
            return json.load(f)
    return {}

def save_leaderboard(board):
    with open(LEADERBOARD_FILE,"w") as f:
        json.dump(board,f,indent=4)

leaderboard = load_leaderboard()

# --- Fade effects ---
def fade_in(surface, speed=10):
    fade = pygame.Surface((WIDTH,HEIGHT))
    fade.fill(BLACK)
    for alpha in range(255,-1,-speed):
        fade.set_alpha(alpha)
        SCREEN.blit(surface,(0,0))
        SCREEN.blit(fade,(0,0))
        pygame.display.update()
        pygame.time.delay(5)

def fade_out(speed=10):
    fade = pygame.Surface((WIDTH,HEIGHT))
    fade.fill(BLACK)
    for alpha in range(0,256,speed):
        fade.set_alpha(alpha)
        SCREEN.blit(fade,(0,0))
        pygame.display.update()
        pygame.time.delay(5)

# --- Card class ---
class Card:
    def __init__(self,x,y,image_file,size, image_id):
        self.rect = pygame.Rect(x,y,size,size)
        img_path = os.path.join(IMAGE_FOLDER,image_file)
        # Load image and fit into the square while preserving aspect ratio
        try:
            self.image = load_image_fit(img_path, size, fill_color=None)
        except Exception:
            # Fallback - create a colored surface with filename text
            self.image = pygame.Surface((size, size))
            self.image.fill(GRAY)
            label = SMALL_FONT.render(os.path.splitext(image_file)[0], True, WHITE)
            self.image.blit(label, label.get_rect(center=(size//2, size//2)))
        self.revealed = False
        self.matched = False
        self.animating = False
        self.flip_progress = 1
        self.size = size
        self.image_id = image_id  # Store the image identifier for matching

    def draw(self,screen,back_image):
        if self.animating:
            if self.flip_progress < self.size//2:
                width = self.size - 2*self.flip_progress
                img = back_image if not self.revealed else self.image
                scaled = pygame.transform.scale(img,(max(1,width),self.size))
                screen.blit(scaled,(self.rect.x+self.flip_progress,self.rect.y))
            else:
                width = 2*(self.flip_progress-self.size//2)
                img = self.image if self.revealed else back_image
                scaled = pygame.transform.scale(img,(max(1,width),self.size))
                screen.blit(scaled,(self.rect.x+self.size//2-width//2,self.rect.y))
            self.flip_progress += ANIMATION_SPEED
            if self.flip_progress>=self.size:
                self.animating=False
                self.flip_progress=0
        else:
            if self.revealed or self.matched:
                screen.blit(self.image,self.rect.topleft)
            else:
                screen.blit(back_image,self.rect.topleft)
        pygame.draw.rect(screen,BLACK,self.rect,2)

# --- Particle for confetti ---
class Particle:
    def __init__(self):
        self.x = random.randint(0,WIDTH)
        self.y = random.randint(-50,-10)
        self.size = random.randint(5,10)
        self.color = random.choice(CONFETTI_COLORS)
        self.speed = random.uniform(2,5)
        self.angle = random.uniform(-0.1,0.1)
    def move(self):
        self.y+=self.speed
        self.x+=self.angle
    def draw(self,screen):
        pygame.draw.rect(screen,self.color,(int(self.x),int(self.y),self.size,self.size))

# --- Draw hover button ---
def draw_button(text,rect,mouse_pos):
    hovered = rect.collidepoint(mouse_pos)
    color = DARK_BLUE if hovered else BLUE
    # rounded button
    pygame.draw.rect(SCREEN, color, rect, border_radius=8)
    label = SMALL_FONT.render(text, True, WHITE)
    SCREEN.blit(label, (rect.x + rect.width // 2 - label.get_width() // 2,
                        rect.y + rect.height // 2 - label.get_height() // 2))

# --- Create cards ---
def create_cards(rows,cols,card_size):
    total_pairs = (rows*cols)//2
    if total_pairs>len(image_files):
        print(f"Warning: Need {total_pairs} unique images but only have {len(image_files)}. Some images will be reused.")
        # Reuse images if we don't have enough
        selected = []
        while len(selected) < total_pairs:
            selected.extend(image_files)
        selected = selected[:total_pairs]
    else:
        selected = random.sample(image_files, total_pairs)
    
    # Create pairs with unique IDs
    card_data = []
    for i, img_file in enumerate(selected):
        card_data.append((img_file, i))  # (image_file, unique_id)
        card_data.append((img_file, i))  # Add the pair
    
    random.shuffle(card_data)
    cards = []
    # center the whole grid on screen
    total_w = cols * card_size + (cols + 1) * PADDING
    total_h = rows * card_size + (rows + 1) * PADDING
    start_x = max(PADDING, (WIDTH - total_w) // 2 + PADDING)
    start_y = max(PADDING, (HEIGHT - total_h) // 2 + TOP_MARGIN - 100)
    for row in range(rows):
        for col in range(cols):
            x = start_x + col * (card_size + PADDING)
            y = start_y + row * (card_size + PADDING)
            img_file, image_id = card_data.pop()
            cards.append(Card(x, y, img_file, card_size, image_id))
    return cards

# --- Difficulty selection ---
def select_difficulty():
    selecting=True
    while selecting:
        mouse_pos = pygame.mouse.get_pos()
        if SIMPLE_MODE:
            SCREEN.fill((240,240,240))
        else:
            SCREEN.blit(get_background_surface(), (0, 0))
        title = FONT.render("Select Difficulty",True,WHITE)
        SCREEN.blit(title,(WIDTH//2-title.get_width()//2,100))

        easy_rect = pygame.Rect(WIDTH//2-100,200,200,50)
        medium_rect = pygame.Rect(WIDTH//2-100,270,200,50)
        hard_rect = pygame.Rect(WIDTH//2-100,340,200,50)

        draw_button("Easy (4x4)",easy_rect,mouse_pos)
        draw_button("Medium (6x6)",medium_rect,mouse_pos)
        draw_button("Hard (8x8)",hard_rect,mouse_pos)

        pygame.display.update()
        for event in pygame.event.get():
            if event.type==pygame.QUIT:
                pygame.quit()
                exit()
            if event.type==pygame.MOUSEBUTTONDOWN:
                if easy_rect.collidepoint(event.pos):
                    return 0  # Start with level 0 (Easy)
                elif medium_rect.collidepoint(event.pos):
                    return 1  # Start with level 1 (Medium)
                elif hard_rect.collidepoint(event.pos):
                    return 2  # Start with level 2 (Hard)
            if event.type==pygame.KEYDOWN and event.key==pygame.K_ESCAPE:
                return 0

# --- Level Complete Screen ---
def show_level_complete(level, time_taken, next_level_available):
    fade_out()
    showing = True
    while showing:
        mouse_pos = pygame.mouse.get_pos()
        if SIMPLE_MODE:
            SCREEN.fill((240,240,240))
        else:
            SCREEN.blit(get_background_surface(), (0, 0))
        
        # Title
        title = FONT.render("Level Complete!", True, GREEN)
        SCREEN.blit(title, (WIDTH//2-title.get_width()//2, 100))
        
        # Level info
        level_text = SMALL_FONT.render(f"Completed: {DIFFICULTIES[level][2]} Level", True, WHITE)
        SCREEN.blit(level_text, (WIDTH//2-level_text.get_width()//2, 180))
        
        time_text = SMALL_FONT.render(f"Time: {time_taken}s", True, WHITE)
        SCREEN.blit(time_text, (WIDTH//2-time_text.get_width()//2, 220))
        
        # Buttons
        next_rect = pygame.Rect(WIDTH//2-100, 300, 200, 50)
        if next_level_available:
            draw_button("Next Level", next_rect, mouse_pos)
        else:
            complete_text = FONT.render("Game Completed!", True, GREEN)
            SCREEN.blit(complete_text, (WIDTH//2-complete_text.get_width()//2, 300))
        
        menu_rect = pygame.Rect(WIDTH//2-100, 370, 200, 50)
        draw_button("Main Menu", menu_rect, mouse_pos)
        
        pygame.display.update()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            if event.type == pygame.MOUSEBUTTONDOWN:
                if next_level_available and next_rect.collidepoint(event.pos):
                    showing = False
                    return level + 1  # Return next level
                if menu_rect.collidepoint(event.pos):
                    showing = False
                    return -1  # Return to menu
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                showing = False
                return -1
    fade_in(SCREEN)

# --- Main game ---
def main_game(start_level=0):
    global back_image
    
    # be defensive: ensure start_level is an int
    current_level = int(start_level or 0)
    total_levels = len(DIFFICULTIES)
    
    while current_level < total_levels:
        rows, cols, level_name = DIFFICULTIES[int(current_level)]
        
        CARD_SIZE_ADJUSTED = min((WIDTH-PADDING*(cols+1))//cols,(HEIGHT-PADDING*(rows+1))//rows)
        back_image = pygame.Surface((CARD_SIZE_ADJUSTED,CARD_SIZE_ADJUSTED))
        back_image.fill(GRAY)
        # Add a simple pattern to the back of cards
        pygame.draw.rect(back_image, DARK_BLUE, (5, 5, CARD_SIZE_ADJUSTED-10, CARD_SIZE_ADJUSTED-10), 3)
        pygame.draw.rect(back_image, DARK_BLUE, (10, 10, CARD_SIZE_ADJUSTED-20, CARD_SIZE_ADJUSTED-20), 1)

        cards = create_cards(rows,cols,CARD_SIZE_ADJUSTED)
        first_card = None
        second_card = None
        clock = pygame.time.Clock()
        score = 0
        start_time = time.time()
        show_confetti=False
        played_win=False
        particles=[]
        can_click = True  # Prevent clicking during animation

        restart_rect = pygame.Rect(WIDTH-150,HEIGHT-50,120,40)
        menu_rect = pygame.Rect(WIDTH-150,HEIGHT-100,120,40)
        running=True
        
        while running:
            if SIMPLE_MODE:
                SCREEN.fill((240,240,240))
            else:
                SCREEN.blit(get_background_surface(), (0, 0))
            mouse_pos = pygame.mouse.get_pos()
            
            # UI
            level_text = SMALL_FONT.render(f"Level: {level_name}", True, WHITE)
            SCREEN.blit(level_text, (10, 10))
            
            score_text = SMALL_FONT.render(f"Score: {score}",True,WHITE)
            SCREEN.blit(score_text,(WIDTH-150,10))
            
            elapsed=int(time.time()-start_time)
            timer_text = SMALL_FONT.render(f"Time: {elapsed}s",True,WHITE)
            SCREEN.blit(timer_text,(WIDTH-150,40))
            
            draw_button("Restart",restart_rect,mouse_pos)
            draw_button("Menu",menu_rect,mouse_pos)

            for event in pygame.event.get():
                if event.type==pygame.QUIT:
                    pygame.quit()
                    exit()
                if event.type==pygame.MOUSEBUTTONDOWN:
                    if restart_rect.collidepoint(event.pos):
                        fade_out()
                        return main_game(int(current_level))  # Restart current level
                    if menu_rect.collidepoint(event.pos):
                        fade_out()
                        return
                    if can_click:  # Only process card clicks if we're not in the middle of an animation
                        for card in cards:
                            if card.rect.collidepoint(event.pos) and not card.revealed and not card.matched and not card.animating:
                                card.revealed = True
                                card.animating = True
                                if flip_sound:
                                    flip_sound.play()
                                if not first_card:
                                    first_card = card
                                elif not second_card:
                                    second_card = card
                                    # Once we have two cards, disable clicking until we resolve the match
                                    can_click = False

            # Check if any card is currently animating
            any_animating = any(card.animating for card in cards)
            
            # Match check - only check when we have two cards and no animations are running
            if first_card and second_card and not any_animating:
                # Compare cards using their image_id
                if first_card.image_id == second_card.image_id:
                    # Match found
                    first_card.matched = True
                    second_card.matched = True
                    score += 1
                    if match_sound:
                        match_sound.play()
                    first_card = None
                    second_card = None
                    can_click = True  # Re-enable clicking
                else:
                    # No match - flip cards back after a delay
                    pygame.time.delay(500)  # Show the cards for 500ms before flipping back
                    first_card.revealed = False
                    second_card.revealed = False
                    first_card.animating = True
                    second_card.animating = True
                    first_card = None
                    second_card = None
                    can_click = True  # Re-enable clicking after starting the flip animation

            # Draw a translucent panel behind the grid to help cards pop
            # compute grid bbox
            grid_w = cols * CARD_SIZE_ADJUSTED + (cols + 1) * PADDING
            grid_h = rows * CARD_SIZE_ADJUSTED + (rows + 1) * PADDING
            grid_x = max(PADDING, (WIDTH - grid_w) // 2 + PADDING)
            grid_y = max(PADDING, (HEIGHT - grid_h) // 2 + TOP_MARGIN - 100)
            panel_rect = pygame.Rect(grid_x - PADDING//2, grid_y - PADDING//2, grid_w + PADDING, grid_h + PADDING)
            draw_panel(panel_rect, alpha=160)

            # Draw card shadows then cards
            for card in cards:
                draw_card_shadow(card.rect)
            for card in cards:
                card.draw(SCREEN,back_image)

            # Win condition - check if all pairs are matched
            total_pairs = (rows * cols) // 2
            if score == total_pairs:
                win_text = FONT.render("Level Complete!",True,GREEN)
                SCREEN.blit(win_text,(WIDTH//2-win_text.get_width()//2,HEIGHT//2))
                show_confetti=True
                if not played_win:
                    if win_sound:
                        win_sound.play()
                    if level_sound:
                        level_sound.play()
                    played_win=True
                    
                    # Save to leaderboard
                    key=f"{rows}x{cols}"
                    best_time=leaderboard.get(key,None)
                    if not best_time or elapsed<best_time:
                        leaderboard[key]=elapsed
                        save_leaderboard(leaderboard)
                    
                    # Wait a bit to show the win message
                    pygame.display.update()
                    pygame.time.delay(2000)
                    
                    # Show level complete screen
                    next_level_available = current_level + 1 < total_levels
                    next_action = show_level_complete(current_level, elapsed, next_level_available)
                    
                    if next_action == -1:  # Return to menu
                        return
                    else:  # Continue to next level
                        current_level = next_action
                        running = False  # Break out of current level loop

            if show_confetti:
                if len(particles)<CONFETTI_COUNT:
                    particles.append(Particle())
                for p in particles:
                    p.move()
                    p.draw(SCREEN)

            pygame.display.update()
            clock.tick(FPS)

# --- Leaderboard ---
def show_leaderboard():
    fade_out()
    viewing=True
    while viewing:
        mouse_pos = pygame.mouse.get_pos()
        if SIMPLE_MODE:
            SCREEN.fill((240,240,240))
        else:
            SCREEN.blit(get_background_surface(), (0, 0))
        title = FONT.render("Leaderboard",True,WHITE)
        SCREEN.blit(title,(WIDTH//2-title.get_width()//2,50))
        y_pos=150
        
        # Draw back button
        back_rect = pygame.Rect(WIDTH//2-100, HEIGHT-100, 200, 50)
        draw_button("Back to Menu", back_rect, mouse_pos)
        
        # Display leaderboard entries
        if leaderboard:
            for diff,time_val in leaderboard.items():
                text = SMALL_FONT.render(f"{diff}: {time_val}s",True,WHITE)
                SCREEN.blit(text,(WIDTH//2-text.get_width()//2,y_pos))
                y_pos+=40
        else:
            no_data = SMALL_FONT.render("No records yet!",True,WHITE)
            SCREEN.blit(no_data,(WIDTH//2-no_data.get_width()//2,y_pos))
            
        pygame.display.update()
        for event in pygame.event.get():
            if event.type==pygame.QUIT:
                pygame.quit()
                exit()
            if event.type==pygame.MOUSEBUTTONDOWN:
                if back_rect.collidepoint(event.pos):
                    viewing=False
            if event.type==pygame.KEYDOWN and event.key==pygame.K_ESCAPE:
                viewing=False
    fade_in(SCREEN)

# --- Main menu ---
def main_menu():
    running=True
    while running:
        mouse_pos=pygame.mouse.get_pos()
        if SIMPLE_MODE:
            SCREEN.fill((240,240,240))
        else:
            SCREEN.blit(get_background_surface(), (0, 0))
        title = FONT.render("Flip Memory Puzzle Game",True,WHITE)
        SCREEN.blit(title,(WIDTH//2-title.get_width()//2,100))

        play_rect=pygame.Rect(WIDTH//2-100,250,200,50)
        leader_rect=pygame.Rect(WIDTH//2-100,320,200,50)
        exit_rect=pygame.Rect(WIDTH//2-100,390,200,50)

        draw_button("Play",play_rect,mouse_pos)
        draw_button("Leaderboard",leader_rect,mouse_pos)
        draw_button("Exit",exit_rect,mouse_pos)

        pygame.display.update()

        for event in pygame.event.get():
            if event.type==pygame.QUIT:
                pygame.quit()
                exit()
            if event.type==pygame.MOUSEBUTTONDOWN:
                if play_rect.collidepoint(event.pos):
                    fade_out()
                    start_level = select_difficulty()
                    start_level = int(start_level or 0)
                    fade_in(SCREEN)
                    main_game(start_level)
                elif leader_rect.collidepoint(event.pos):
                    show_leaderboard()
                elif exit_rect.collidepoint(event.pos):
                    pygame.quit()
                    exit()

# --- Run game ---
if __name__ == "__main__":
    main_menu()