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

FONT = pygame.font.SysFont('Arial',36)
SMALL_FONT = pygame.font.SysFont('Arial',24)

# Global variables
CARD_SIZE = 100
PADDING = 20
FPS = 60
ANIMATION_SPEED = 20
CONFETTI_COUNT = 100
IMAGE_FOLDER = "images"
LEADERBOARD_FILE = "leaderboard.json"

# --- Check images folder ---
if not os.path.exists(IMAGE_FOLDER):
    os.makedirs(IMAGE_FOLDER)
    print(f"Created '{IMAGE_FOLDER}' folder. Please add your card images there.")

# Load images
image_files = [f for f in os.listdir(IMAGE_FOLDER) if f.endswith((".png", ".jpg", ".jpeg"))]
if len(image_files) == 0:
    # Create placeholder images if none exist
    print("No images found in the images folder! Creating placeholder images...")
    create_placeholder_images()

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

# --- Sounds ---
def load_sound(path):
    if os.path.exists(path):
        return pygame.mixer.Sound(path)
    return None

flip_sound = load_sound("sounds/flip.wav")
match_sound = load_sound("sounds/match.wav")
win_sound = load_sound("sounds/win.wav")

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
    def __init__(self,x,y,image_file,size):
        self.rect = pygame.Rect(x,y,size,size)
        self.image = pygame.image.load(os.path.join(IMAGE_FOLDER,image_file))
        self.image = pygame.transform.scale(self.image,(size,size))
        self.revealed = False
        self.matched = False
        self.animating = False
        self.flip_progress =1
        self.size = size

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
    if rect.collidepoint(mouse_pos):
        pygame.draw.rect(SCREEN,DARK_BLUE,rect)
    else:
        pygame.draw.rect(SCREEN,BLUE,rect)
    label = SMALL_FONT.render(text,True,WHITE)
    SCREEN.blit(label,(rect.x+rect.width//2-label.get_width()//2,rect.y+rect.height//2-label.get_height()//2))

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
    
    selected = selected * 2
    random.shuffle(selected)
    cards=[]
    for row in range(rows):
        for col in range(cols):
            x=PADDING+col*(card_size+PADDING)
            y=PADDING+row*(card_size+PADDING)
            img_file = selected.pop()
            cards.append(Card(x,y,img_file,card_size))
    return cards

# --- Difficulty selection ---
def select_difficulty():
    selecting=True
    while selecting:
        mouse_pos = pygame.mouse.get_pos()
        SCREEN.fill(BLUE)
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
                    return 4,4
                elif medium_rect.collidepoint(event.pos):
                    return 6,6
                elif hard_rect.collidepoint(event.pos):
                    return 8,8
            if event.type==pygame.KEYDOWN and event.key==pygame.K_ESCAPE:
                return 4,4

# --- Main game ---
def main_game(rows,cols):
    global back_image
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

    restart_rect = pygame.Rect(WIDTH-150,HEIGHT-50,120,40)
    menu_rect = pygame.Rect(WIDTH-150,HEIGHT-100,120,40)  # Added menu button
    running=True
    while running:
        SCREEN.fill(BLUE)
        mouse_pos = pygame.mouse.get_pos()
        # UI
        score_text = SMALL_FONT.render(f"Score: {score}",True,WHITE)
        SCREEN.blit(score_text,(WIDTH-150,10))
        elapsed=int(time.time()-start_time)
        timer_text = SMALL_FONT.render(f"Time: {elapsed}s",True,WHITE)
        SCREEN.blit(timer_text,(WIDTH-150,40))
        draw_button("Restart",restart_rect,mouse_pos)
        draw_button("Menu",menu_rect,mouse_pos)  # Draw menu button

        for event in pygame.event.get():
            if event.type==pygame.QUIT:
                pygame.quit()
                exit()
            if event.type==pygame.MOUSEBUTTONDOWN:
                if restart_rect.collidepoint(event.pos):
                    fade_out()
                    main_game(rows,cols)
                    return
                if menu_rect.collidepoint(event.pos):  # Menu button functionality
                    fade_out()
                    return
                for card in cards:
                    if card.rect.collidepoint(event.pos) and not card.revealed and not card.matched and not card.animating:
                        card.revealed=True
                        card.animating=True
                        if flip_sound:
                            flip_sound.play()
                        if not first_card:
                            first_card=card
                        elif not second_card:
                            second_card=card

        # Match check - simplified approach
        if first_card and second_card and not first_card.animating and not second_card.animating:
            # Simple image comparison based on file path
            first_path = os.path.join(IMAGE_FOLDER, os.path.basename(first_card.image.get_abs_path() if hasattr(first_card.image, 'get_abs_path') else ""))
            second_path = os.path.join(IMAGE_FOLDER, os.path.basename(second_card.image.get_abs_path() if hasattr(second_card.image, 'get_abs_path') else ""))
            
            # Compare image file names (simpler approach)
            first_filename = os.path.basename(first_card.image.get_abs_path()) if hasattr(first_card.image, 'get_abs_path') else ""
            second_filename = os.path.basename(second_card.image.get_abs_path()) if hasattr(second_card.image, 'get_abs_path') else ""
            
            if first_filename == second_filename:
                first_card.matched=True
                second_card.matched=True
                score+=1  # Only add to score when cards match
                if match_sound:
                    match_sound.play()
            else:
                pygame.time.delay(500)
                first_card.revealed=False
                second_card.revealed=False
                first_card.animating=True
                second_card.animating=True
                
            first_card=None
            second_card=None

        for card in cards:
            card.draw(SCREEN,back_image)

        # Win condition - check if all pairs are matched
        total_pairs = (rows * cols) // 2
        if score == total_pairs:
            win_text = FONT.render("You Win!",True,GREEN)
            SCREEN.blit(win_text,(WIDTH//2-win_text.get_width()//2,HEIGHT//2))
            show_confetti=True
            if not played_win:
                if win_sound:
                    win_sound.play()
                played_win=True
                key=f"{rows}x{cols}"
                best_time=leaderboard.get(key,None)
                if not best_time or elapsed<best_time:
                    leaderboard[key]=elapsed
                    save_leaderboard(leaderboard)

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
        SCREEN.fill(BLUE)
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
        SCREEN.fill(BLUE)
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
                    rows,cols=select_difficulty()
                    fade_in(SCREEN)
                    main_game(rows,cols)
                elif leader_rect.collidepoint(event.pos):
                    show_leaderboard()
                elif exit_rect.collidepoint(event.pos):
                    pygame.quit()
                    exit()

# --- Run game ---
if __name__ == "__main__":
    main_menu() 