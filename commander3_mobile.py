#!/usr/bin/env python3
"""
Space Commander 3 - Mobile Touch Edition (Redesigned)
A real-time strategy space game optimized for smartphone touch interfaces
Features:
- Graphics-first interface with minimal text
- Visual icons and symbols for resources and ships
- Touch-optimized controls with large buttons and gestures
- Colony ships must physically visit planets to colonize
- Simplified, intuitive menu system
"""

import pygame
import numpy as np
import json
import os
import math
import time
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Tuple
from enum import Enum


# ==================== CONSTANTS ====================

# Screen dimensions (5.3-inch smartphone portrait - 720x1280)
SCREEN_WIDTH = 720
SCREEN_HEIGHT = 1280

# Colors
COLOR_BLACK = (0, 0, 0)
COLOR_WHITE = (255, 255, 255)
COLOR_SPACE_BLUE = (10, 20, 40)
COLOR_UI_BG = (20, 30, 50, 200)  # Semi-transparent
COLOR_UI_BORDER = (0, 200, 255)
COLOR_BUTTON = (30, 50, 80)
COLOR_BUTTON_HOVER = (50, 70, 100)
COLOR_TEXT = (200, 230, 255)
COLOR_SUCCESS = (0, 255, 100)
COLOR_DANGER = (255, 50, 50)
COLOR_WARNING = (255, 200, 0)

# Visual theme colors
COLOR_ICON_RESOURCE = (255, 215, 0)  # Gold
COLOR_ICON_FUEL = (0, 255, 255)  # Cyan
COLOR_ICON_SCIENCE = (150, 100, 255)  # Purple

# Planet colors
COLOR_PLANET_COLONIZED = (0, 255, 100)
COLOR_PLANET_UNCOLONIZED = (100, 100, 100)
COLOR_PLANET_SCANNED = (150, 200, 255)
COLOR_PLANET_VISITED = (255, 200, 100)

# Ship colors by type
COLOR_SHIP_SCOUT = (0, 255, 255)
COLOR_SHIP_FIGHTER = (255, 50, 50)
COLOR_SHIP_COLONY = (255, 255, 0)
COLOR_SHIP_SCIENCE = (150, 100, 255)
COLOR_SHIP_CARGO = (255, 150, 0)
COLOR_SHIP_MINER = (180, 120, 50)

COLOR_ENEMY = (255, 0, 100)

# Game state file
SAVE_FILE = "game_state.dat"

# UI Constants
ICON_SIZE = 28
BUTTON_MIN_SIZE = 55  # Minimum button size for touch
HEADER_HEIGHT = 100
FOOTER_HEIGHT = 70


# ==================== ENUMS AND DATA CLASSES ====================

class ShipType(Enum):
    SCOUT = "Scout"
    FIGHTER = "Fighter"
    DESTROYER = "Destroyer"
    COLONY = "Colony"
    SCIENCE = "Science"
    CARGO = "Cargo"
    MINER = "Miner"
    CAPITAL = "Capital"


class TechType(Enum):
    WEAPONS = "Weapons"
    SHIELDS = "Shields"
    ENGINES = "Engines"
    SCANNERS = "Scanners"
    HYPERDRIVE = "Hyperdrive"
    MINING = "Mining"
    TELEPORT = "Teleport"


@dataclass
class Technology:
    """Technology upgrade system"""
    weapons: int = 1
    shields: int = 0
    engines: int = 1
    scanners: int = 1
    hyperdrive: int = 1
    mining: int = 1
    teleport: int = 0
    
    def get_cost(self, tech_type: TechType) -> int:
        """Get cost for next level"""
        current_level = getattr(self, tech_type.name.lower())
        base_cost = 200
        return int(base_cost * (1.5 ** current_level))


@dataclass
class Ship:
    """Player ship with real-time mechanics"""
    id: str
    name: str
    ship_type: ShipType
    system: str
    position: Tuple[float, float]
    
    health: int = 100
    max_health: int = 100
    fuel: int = 100
    max_fuel: int = 100
    
    # Travel
    target_system: Optional[str] = None
    travel_progress: float = 0.0
    travel_start_time: Optional[float] = None
    travel_duration: float = 0.0
    
    # Actions
    scanning_target: Optional[str] = None
    scan_progress: float = 0.0
    scan_start_time: Optional[float] = None
    
    mining_target: Optional[str] = None
    mining_progress: float = 0.0
    
    combat_target: Optional[str] = None
    
    selected: bool = False
    
    def get_color(self) -> Tuple[int, int, int]:
        """Get ship color based on type"""
        color_map = {
            ShipType.SCOUT: COLOR_SHIP_SCOUT,
            ShipType.FIGHTER: COLOR_SHIP_FIGHTER,
            ShipType.DESTROYER: COLOR_SHIP_FIGHTER,
            ShipType.CAPITAL: COLOR_SHIP_FIGHTER,
            ShipType.COLONY: COLOR_SHIP_COLONY,
            ShipType.SCIENCE: COLOR_SHIP_SCIENCE,
            ShipType.CARGO: COLOR_SHIP_CARGO,
            ShipType.MINER: COLOR_SHIP_MINER,
        }
        return color_map.get(self.ship_type, COLOR_WHITE)
    
    def get_icon_char(self) -> str:
        """Get icon character for ship type"""
        icons = {
            ShipType.SCOUT: "◊",
            ShipType.FIGHTER: "▲",
            ShipType.DESTROYER: "◆",
            ShipType.CAPITAL: "★",
            ShipType.COLONY: "●",
            ShipType.SCIENCE: "◯",
            ShipType.CARGO: "■",
            ShipType.MINER: "⬟",
        }
        return icons.get(self.ship_type, "●")
    
    def is_combat_capable(self) -> bool:
        return self.ship_type in [ShipType.FIGHTER, ShipType.DESTROYER, ShipType.CAPITAL]
    
    def can_scan(self) -> bool:
        return self.ship_type in [ShipType.SCOUT, ShipType.SCIENCE]
    
    def can_colonize(self) -> bool:
        return self.ship_type == ShipType.COLONY


@dataclass
class Planet:
    """Planet in a star system"""
    id: str
    name: str
    system: str
    position: Tuple[float, float]
    radius: int = 20
    
    colonized: bool = False
    scanned: bool = False
    visited_by_colony_ship: bool = False  # NEW: Track if colony ship has visited
    
    population: int = 0
    resources: int = 0
    deuterium: int = 0
    
    mining_stations: int = 0
    defenses: int = 0
    
    def get_color(self) -> Tuple[int, int, int]:
        """Get planet display color"""
        if self.colonized:
            return COLOR_PLANET_COLONIZED
        elif self.visited_by_colony_ship:
            return COLOR_PLANET_VISITED
        elif self.scanned:
            return COLOR_PLANET_SCANNED
        else:
            return COLOR_PLANET_UNCOLONIZED
    
    def get_icon(self) -> str:
        """Get visual icon for planet status"""
        if self.colonized:
            return "◉"  # Colonized
        elif self.visited_by_colony_ship:
            return "◎"  # Ready to colonize
        elif self.scanned:
            return "○"  # Scanned
        else:
            return "●"  # Unknown


@dataclass
class StarSystem:
    """Star system containing planets"""
    id: str
    name: str
    position: Tuple[float, float]
    discovered: bool = False
    planets: List[str] = field(default_factory=list)
    star_color: Tuple[int, int, int] = (255, 255, 200)


@dataclass
class Enemy:
    """Enemy ship"""
    id: str
    name: str
    system: str
    position: Tuple[float, float]
    health: int = 100
    max_health: int = 100
    weapons: int = 10
    shields: int = 5


@dataclass
class GameState:
    """Main game state"""
    player_name: str = "Commander"
    
    resources: int = 1000
    deuterium: int = 500
    
    tech: Technology = field(default_factory=Technology)
    
    star_systems: Dict[str, StarSystem] = field(default_factory=dict)
    planets: Dict[str, Planet] = field(default_factory=dict)
    ships: Dict[str, Ship] = field(default_factory=dict)
    enemies: Dict[str, Enemy] = field(default_factory=dict)
    
    current_system: str = "Sol"
    
    last_update_time: float = 0.0
    game_start_time: float = 0.0
    
    selected_ship_id: Optional[str] = None
    selected_planet_id: Optional[str] = None
    
    log: List[str] = field(default_factory=list)
    
    def add_log(self, message: str):
        """Add log entry"""
        timestamp = time.strftime("%H:%M:%S")
        self.log.append(f"[{timestamp}] {message}")
        if len(self.log) > 100:
            self.log = self.log[-100:]


# ==================== GAME INITIALIZATION ====================

def create_new_game(player_name: str) -> GameState:
    """Create a new game"""
    game = GameState()
    game.player_name = player_name
    game.game_start_time = time.time()
    game.last_update_time = time.time()
    
    # Create 3 starting systems
    systems = [
        ("Sol", (500, 500), True),
        ("Alpha Centauri", (300, 700), False),
        ("Sirius", (700, 300), False),
    ]
    
    planet_id_counter = 0
    
    for sys_id, (sys_name, sys_pos, discovered) in enumerate(systems):
        system = StarSystem(
            id=f"sys_{sys_id}",
            name=sys_name,
            position=sys_pos,
            discovered=discovered,
            planets=[]
        )
        game.star_systems[system.id] = system
        
        # Create 9 planets per system
        for p_idx in range(9):
            angle = (p_idx * 40) * math.pi / 180
            distance = 150 + (p_idx * 50)
            px = 400 + distance * math.cos(angle)
            py = 400 + distance * math.sin(angle)
            
            planet = Planet(
                id=f"planet_{planet_id_counter}",
                name=f"{sys_name} {chr(65+p_idx)}",
                system=system.id,
                position=(px, py),
                radius=15 + (p_idx % 3) * 5,
                colonized=(sys_id == 0 and p_idx == 0),
                scanned=(sys_id == 0),
                visited_by_colony_ship=(sys_id == 0 and p_idx == 0),
                population=1000000 if (sys_id == 0 and p_idx == 0) else 0,
                resources=50 + (p_idx * 20),
                deuterium=30 + (p_idx * 15),
            )
            
            game.planets[planet.id] = planet
            system.planets.append(planet.id)
            planet_id_counter += 1
    
    game.current_system = "sys_0"  # Sol
    
    # Create starting fleet
    starting_ships = [
        ("Enterprise", ShipType.SCOUT, (300, 300)),
        ("Defender", ShipType.FIGHTER, (320, 320)),
        ("Pioneer", ShipType.COLONY, (280, 280)),
        ("Discovery", ShipType.SCIENCE, (340, 340)),
    ]
    
    for idx, (name, ship_type, pos) in enumerate(starting_ships):
        ship = Ship(
            id=f"ship_{idx}",
            name=name,
            ship_type=ship_type,
            system="sys_0",
            position=pos
        )
        game.ships[ship.id] = ship
    
    game.add_log(f"Welcome Commander {player_name}!")
    game.add_log("🚀 Starting from Sol System")
    game.add_log("📡 4 ships ready")
    
    return game


# ==================== GAME LOGIC ====================

def update_game_state(game: GameState, dt: float):
    """Update game state"""
    current_time = time.time()
    
    # Update all ships
    for ship in game.ships.values():
        # Travel updates
        if ship.target_system is not None and ship.travel_start_time is not None:
            elapsed = current_time - ship.travel_start_time
            ship.travel_progress = min(1.0, elapsed / ship.travel_duration)
            
            if ship.travel_progress >= 1.0:
                ship.system = ship.target_system
                ship.target_system = None
                ship.travel_start_time = None
                ship.travel_progress = 0.0
                ship.position = (400, 400)
                game.add_log(f"✓ {ship.name} arrived")
                
                if not game.star_systems[ship.system].discovered:
                    game.star_systems[ship.system].discovered = True
                    game.add_log(f"⭐ New system discovered!")
                
                # Check if colony ship arrived at a planet
                if ship.can_colonize():
                    check_colony_ship_at_planets(game, ship)
        
        # Scanning updates
        if ship.scanning_target is not None and ship.scan_start_time is not None:
            elapsed = current_time - ship.scan_start_time
            scan_duration = 10.0 / (1 + game.tech.scanners * 0.1)
            ship.scan_progress = min(1.0, elapsed / scan_duration)
            
            if ship.scan_progress >= 1.0:
                planet = game.planets[ship.scanning_target]
                planet.scanned = True
                ship.scanning_target = None
                ship.scan_start_time = None
                ship.scan_progress = 0.0
                game.add_log(f"📡 {planet.name} scanned")
        
        # Mining updates
        if ship.mining_target is not None:
            ship.mining_progress += dt * (1 + game.tech.mining * 0.1)
            if ship.mining_progress >= 100:
                planet = game.planets.get(ship.mining_target)
                if planet and planet.resources > 0:
                    amount = 10 + game.tech.mining * 2
                    game.resources += amount
                    planet.resources = max(0, planet.resources - amount)
                    ship.mining_progress = 0
                    game.add_log(f"⛏ +{amount} resources")
        
        # Combat updates
        if ship.combat_target is not None:
            enemy = game.enemies.get(ship.combat_target)
            if enemy and enemy.system == ship.system:
                if ship.health > 0 and enemy.health > 0:
                    damage_to_enemy = max(1, (5 + game.tech.weapons * 2) - enemy.shields)
                    enemy.health -= damage_to_enemy * dt
                    
                    damage_to_ship = max(1, enemy.weapons - game.tech.shields)
                    ship.health -= damage_to_ship * dt
                    
                    if enemy.health <= 0:
                        game.add_log(f"⚔ Enemy destroyed!")
                        del game.enemies[enemy.id]
                        ship.combat_target = None
                        game.resources += 100
                    elif ship.health <= 0:
                        game.add_log(f"💥 {ship.name} destroyed!")
                        del game.ships[ship.id]
            else:
                ship.combat_target = None
    
    # Resource generation
    for planet in game.planets.values():
        if planet.colonized and planet.population > 0:
            res_gen = (planet.population // 100000) + (planet.mining_stations * 5)
            game.resources += res_gen * dt / 60


def check_colony_ship_at_planets(game: GameState, colony_ship: Ship):
    """Check if colony ship is near any uncolonized planets and mark them as visited"""
    system = game.star_systems[colony_ship.system]
    for planet_id in system.planets:
        planet = game.planets[planet_id]
        if not planet.colonized:
            # Calculate distance to planet
            dx = planet.position[0] - colony_ship.position[0]
            dy = planet.position[1] - colony_ship.position[1]
            distance = math.sqrt(dx*dx + dy*dy)
            
            # If close enough (within 100 units), mark as visited
            if distance < 100 and not planet.visited_by_colony_ship:
                planet.visited_by_colony_ship = True
                game.add_log(f"🚀 {planet.name} ready to colonize!")


def calculate_travel_time(game: GameState, from_system: str, to_system: str) -> float:
    """Calculate travel time between systems"""
    sys1 = game.star_systems[from_system]
    sys2 = game.star_systems[to_system]
    
    dx = sys2.position[0] - sys1.position[0]
    dy = sys2.position[1] - sys1.position[1]
    distance = math.sqrt(dx*dx + dy*dy)
    
    base_time = min(distance * 0.2, 120)
    time_reduction = game.tech.hyperdrive * 0.05
    actual_time = base_time * (1 - min(0.9, time_reduction))
    
    return max(5.0, actual_time)


def calculate_fuel_cost(game: GameState, from_system: str, to_system: str) -> int:
    """Calculate fuel cost for travel"""
    sys1 = game.star_systems[from_system]
    sys2 = game.star_systems[to_system]
    
    dx = sys2.position[0] - sys1.position[0]
    dy = sys2.position[1] - sys1.position[1]
    distance = math.sqrt(dx*dx + dy*dy)
    
    base_cost = int(distance * 0.1)
    cost_reduction = game.tech.engines * 0.02
    actual_cost = int(base_cost * (1 - min(0.8, cost_reduction)))
    
    return max(5, actual_cost)


# ==================== SAVE/LOAD ====================

def save_game(game: GameState):
    """Save game state"""
    try:
        save_data = {
            'player_name': game.player_name,
            'resources': game.resources,
            'deuterium': game.deuterium,
            'tech': asdict(game.tech),
            'star_systems': {k: asdict(v) for k, v in game.star_systems.items()},
            'planets': {k: asdict(v) for k, v in game.planets.items()},
            'ships': {k: asdict(v) for k, v in game.ships.items()},
            'enemies': {k: asdict(v) for k, v in game.enemies.items()},
            'current_system': game.current_system,
            'game_start_time': game.game_start_time,
            'log': game.log,
        }
        
        with open(SAVE_FILE, 'w') as f:
            json.dump(save_data, f, indent=2)
        
        return True
    except Exception as e:
        print(f"Error saving: {e}")
        return False


def load_game() -> Optional[GameState]:
    """Load game state"""
    try:
        if not os.path.exists(SAVE_FILE):
            return None
        
        with open(SAVE_FILE, 'r') as f:
            data = json.load(f)
        
        game = GameState()
        game.player_name = data['player_name']
        game.resources = data['resources']
        game.deuterium = data['deuterium']
        
        tech_data = data['tech']
        game.tech = Technology(**tech_data)
        
        for sys_id, sys_data in data['star_systems'].items():
            system = StarSystem(**sys_data)
            game.star_systems[sys_id] = system
        
        for planet_id, planet_data in data['planets'].items():
            planet = Planet(**planet_data)
            game.planets[planet_id] = planet
        
        for ship_id, ship_data in data['ships'].items():
            ship_data['ship_type'] = ShipType[ship_data['ship_type']]
            ship = Ship(**ship_data)
            game.ships[ship_id] = ship
        
        for enemy_id, enemy_data in data['enemies'].items():
            enemy = Enemy(**enemy_data)
            game.enemies[enemy_id] = enemy
        
        game.current_system = data['current_system']
        game.game_start_time = data['game_start_time']
        game.log = data['log']
        game.last_update_time = time.time()
        
        return game
    except Exception as e:
        print(f"Error loading: {e}")
        return None


# ==================== UI UTILITIES ====================

def draw_icon_circle(surface: pygame.Surface, pos: Tuple[int, int], 
                     radius: int, color: Tuple[int, int, int], 
                     icon: str, font: pygame.font.Font):
    """Draw a circular icon with symbol"""
    pygame.draw.circle(surface, color, pos, radius)
    pygame.draw.circle(surface, COLOR_WHITE, pos, radius, 2)
    
    icon_surf = font.render(icon, True, COLOR_WHITE)
    icon_rect = icon_surf.get_rect(center=pos)
    surface.blit(icon_surf, icon_rect)


def draw_progress_bar(surface: pygame.Surface, rect: pygame.Rect, 
                      progress: float, color: Tuple[int, int, int],
                      bg_color: Tuple[int, int, int] = (40, 40, 40)):
    """Draw visual progress bar"""
    pygame.draw.rect(surface, bg_color, rect)
    fill_width = int(rect.width * progress)
    fill_rect = pygame.Rect(rect.x, rect.y, fill_width, rect.height)
    pygame.draw.rect(surface, color, fill_rect)
    pygame.draw.rect(surface, COLOR_WHITE, rect, 2)


def draw_resource_icon(surface: pygame.Surface, pos: Tuple[int, int], 
                       icon: str, amount: int, font: pygame.font.Font, 
                       color: Tuple[int, int, int]):
    """Draw resource with icon"""
    icon_surf = font.render(icon, True, color)
    surface.blit(icon_surf, pos)
    
    text_surf = font.render(str(amount), True, COLOR_TEXT)
    surface.blit(text_surf, (pos[0] + 40, pos[1]))


# ==================== UI COMPONENTS ====================

class IconButton:
    """Touch-friendly icon button"""
    def __init__(self, rect: pygame.Rect, icon: str, color: Tuple[int, int, int], callback):
        self.rect = rect
        self.icon = icon
        self.color = color
        self.callback = callback
        self.hover = False
    
    def draw(self, screen: pygame.Surface, font: pygame.font.Font):
        """Draw button"""
        color = COLOR_BUTTON_HOVER if self.hover else self.color
        pygame.draw.rect(screen, color, self.rect, border_radius=10)
        pygame.draw.rect(screen, COLOR_UI_BORDER, self.rect, 3, border_radius=10)
        
        icon_surf = font.render(self.icon, True, COLOR_WHITE)
        icon_rect = icon_surf.get_rect(center=self.rect.center)
        screen.blit(icon_surf, icon_rect)
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle events"""
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.callback()
                return True
        elif event.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(event.pos)
        return False


class Button:
    """Touch-friendly button with text"""
    def __init__(self, rect: pygame.Rect, text: str, color: Tuple[int, int, int], callback):
        self.rect = rect
        self.text = text
        self.color = color
        self.callback = callback
        self.hover = False
    
    def draw(self, screen: pygame.Surface, font: pygame.font.Font):
        """Draw button"""
        color = COLOR_BUTTON_HOVER if self.hover else self.color
        pygame.draw.rect(screen, color, self.rect, border_radius=8)
        pygame.draw.rect(screen, COLOR_UI_BORDER, self.rect, 2, border_radius=8)
        
        text_surf = font.render(self.text, True, COLOR_TEXT)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)
    
    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle events"""
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.callback()
                return True
        elif event.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(event.pos)
        return False


# ==================== MAIN GAME CLASS ====================

class SpaceCommander3:
    """Main game class"""
    
    def __init__(self):
        pygame.init()
        
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Space Commander 3 - Mobile")
        
        # Fonts - optimized for 5.3" screen
        self.font_huge = pygame.font.Font(None, 64)
        self.font_large = pygame.font.Font(None, 42)
        self.font_medium = pygame.font.Font(None, 28)
        self.font_small = pygame.font.Font(None, 20)
        
        self.game: Optional[GameState] = None
        self.running = True
        self.clock = pygame.time.Clock()
        
        # UI state
        self.current_view = "main"
        
        # UI elements
        self.buttons: List[Button] = []
        self.icon_buttons: List[IconButton] = []
        
        # Camera
        self.camera_offset = [0, 0]
        self.zoom = 1.0
        
        # Touch/Drag
        self.dragging = False
        self.drag_start_pos = (0, 0)
        self.last_camera_offset = [0, 0]
        
        # Animations
        self.animations = []
        self.pulse = 0  # For pulsing effects
        
        # Initialize game immediately
        self.game = create_new_game("Commander")
        self.setup_main_view_ui()
    
    def run(self):
        """Main game loop"""
        last_time = time.time()
        
        while self.running:
            current_time = time.time()
            dt = current_time - last_time
            last_time = current_time
            
            # Update pulse animation
            self.pulse = (self.pulse + dt * 2) % (math.pi * 2)
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                else:
                    self.handle_event(event)
            
            if self.game and self.current_view in ["main", "ship_menu", "planet_menu"]:
                update_game_state(self.game, dt)
            
            self.draw()
            
            pygame.display.flip()
            self.clock.tick(60)
        
        pygame.quit()
    
    def handle_event(self, event: pygame.event.Event):
        """Handle input events"""
        # Handle icon buttons first
        for btn in self.icon_buttons:
            if btn.handle_event(event):
                return
        
        # Handle text buttons
        for btn in self.buttons:
            if btn.handle_event(event):
                return
        
        # View-specific handling
        if self.current_view == "main":
            self.handle_main_view_input(event)
        elif self.current_view == "galaxy":
            self.handle_galaxy_view_input(event)
    
    def handle_main_view_input(self, event: pygame.event.Event):
        """Handle main system view input"""
        if event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = event.pos
            
            # Check if in map area
            if HEADER_HEIGHT < mouse_pos[1] < SCREEN_HEIGHT - FOOTER_HEIGHT:
                self.dragging = True
                self.drag_start_pos = mouse_pos
                self.last_camera_offset = self.camera_offset.copy()
            
            # Check ship clicks
            for ship in self.game.ships.values():
                if ship.system == self.game.current_system:
                    ship_x, ship_y = self.world_to_screen(ship.position)
                    dist = math.sqrt((mouse_pos[0] - ship_x)**2 + (mouse_pos[1] - ship_y)**2)
                    if dist < 30:  # Larger touch target
                        self.game.selected_ship_id = ship.id
                        self.game.selected_planet_id = None
                        self.current_view = "ship_menu"
                        self.setup_ship_menu_ui()
                        self.dragging = False
                        return
            
            # Check planet clicks
            system = self.game.star_systems[self.game.current_system]
            for planet_id in system.planets:
                planet = self.game.planets[planet_id]
                planet_x, planet_y = self.world_to_screen(planet.position)
                dist = math.sqrt((mouse_pos[0] - planet_x)**2 + (mouse_pos[1] - planet_y)**2)
                if dist < planet.radius + 20:  # Larger touch target
                    self.game.selected_planet_id = planet_id
                    self.game.selected_ship_id = None
                    if planet.scanned or planet.colonized:
                        self.current_view = "planet_menu"
                        self.setup_planet_menu_ui()
                    self.dragging = False
                    return
        
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                mouse_pos = event.pos
                dx = mouse_pos[0] - self.drag_start_pos[0]
                dy = mouse_pos[1] - self.drag_start_pos[1]
                
                self.camera_offset[0] = self.last_camera_offset[0] + dx
                self.camera_offset[1] = self.last_camera_offset[1] + dy
                
                max_offset = 400
                self.camera_offset[0] = max(-max_offset, min(max_offset, self.camera_offset[0]))
                self.camera_offset[1] = max(-max_offset, min(max_offset, self.camera_offset[1]))
    
    def handle_galaxy_view_input(self, event: pygame.event.Event):
        """Handle galaxy view input"""
        if event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = event.pos
            
            if HEADER_HEIGHT < mouse_pos[1] < SCREEN_HEIGHT - FOOTER_HEIGHT:
                self.dragging = True
                self.drag_start_pos = mouse_pos
                self.last_camera_offset = self.camera_offset.copy()
            
            # Check system clicks
            for system in self.game.star_systems.values():
                if system.discovered:
                    sys_x = int(system.position[0] * 0.7) + 50 + self.camera_offset[0]
                    sys_y = int(system.position[1] * 0.7) + HEADER_HEIGHT + 100 + self.camera_offset[1]
                    dist = math.sqrt((mouse_pos[0] - sys_x)**2 + (mouse_pos[1] - sys_y)**2)
                    if dist < 40:  # Larger touch target
                        self.game.current_system = system.id
                        self.current_view = "main"
                        self.camera_offset = [0, 0]
                        self.setup_main_view_ui()
                        self.dragging = False
                        return
        
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                mouse_pos = event.pos
                dx = mouse_pos[0] - self.drag_start_pos[0]
                dy = mouse_pos[1] - self.drag_start_pos[1]
                
                self.camera_offset[0] = self.last_camera_offset[0] + dx
                self.camera_offset[1] = self.last_camera_offset[1] + dy
    
    def world_to_screen(self, world_pos: Tuple[float, float]) -> Tuple[int, int]:
        """Convert world coordinates to screen"""
        x = int(world_pos[0]) + self.camera_offset[0]
        y = int(world_pos[1]) + self.camera_offset[1] + HEADER_HEIGHT
        return (x, y)
    
    def draw(self):
        """Draw current view"""
        self.screen.fill(COLOR_SPACE_BLUE)
        
        # Draw stars background
        self.draw_stars()
        
        if self.current_view == "main":
            self.draw_main_view()
        elif self.current_view == "ship_menu":
            self.draw_ship_menu()
        elif self.current_view == "planet_menu":
            self.draw_planet_menu()
        elif self.current_view == "galaxy":
            self.draw_galaxy_view()
        elif self.current_view == "tech":
            self.draw_tech_view()
    
    def draw_stars(self):
        """Draw animated star field background"""
        np.random.seed(42)  # Consistent stars
        for i in range(100):
            x = int((hash(i) % SCREEN_WIDTH))
            y = int((hash(i*2) % SCREEN_HEIGHT))
            brightness = 100 + int(50 * math.sin(self.pulse + i))
            color = (brightness, brightness, brightness)
            pygame.draw.circle(self.screen, color, (x, y), 1)
    
    def draw_header(self):
        """Draw header with visual resource indicators"""
        # Semi-transparent header
        header_surf = pygame.Surface((SCREEN_WIDTH, HEADER_HEIGHT))
        header_surf.set_alpha(230)
        header_surf.fill(COLOR_UI_BG[0:3])
        self.screen.blit(header_surf, (0, 0))
        pygame.draw.line(self.screen, COLOR_UI_BORDER, (0, HEADER_HEIGHT), 
                        (SCREEN_WIDTH, HEADER_HEIGHT), 3)
        
        # Resources with icons (compact)
        y = 10
        draw_resource_icon(self.screen, (15, y), "💰", int(self.game.resources), 
                          self.font_small, COLOR_ICON_RESOURCE)
        draw_resource_icon(self.screen, (15, y + 28), "⚡", int(self.game.deuterium), 
                          self.font_small, COLOR_ICON_FUEL)
        
        # Ship count with icon (compact)
        ship_icon = self.font_small.render("🚀", True, COLOR_WHITE)
        self.screen.blit(ship_icon, (15, y + 56))
        ship_count = self.font_small.render(f"×{len(self.game.ships)}", True, COLOR_TEXT)
        self.screen.blit(ship_count, (45, y + 60))
        
        # System name with icon (right side)
        system = self.game.star_systems.get(self.game.current_system)
        if system:
            sys_icon = self.font_medium.render("⭐", True, (255, 200, 100))
            self.screen.blit(sys_icon, (SCREEN_WIDTH - 120, y + 10))
            sys_text = self.font_small.render(system.name[:12], True, COLOR_WARNING)
            self.screen.blit(sys_text, (SCREEN_WIDTH - 115, y + 45))
    
    def draw_footer(self):
        """Draw footer with status"""
        footer_y = SCREEN_HEIGHT - FOOTER_HEIGHT
        
        # Semi-transparent footer
        footer_surf = pygame.Surface((SCREEN_WIDTH, FOOTER_HEIGHT))
        footer_surf.set_alpha(230)
        footer_surf.fill(COLOR_UI_BG[0:3])
        self.screen.blit(footer_surf, (0, footer_y))
        pygame.draw.line(self.screen, COLOR_UI_BORDER, (0, footer_y), 
                        (SCREEN_WIDTH, footer_y), 3)
        
        # Last log with icon (compact)
        if self.game and len(self.game.log) > 0:
            log_text = self.font_small.render(self.game.log[-1][:50], True, COLOR_TEXT)
            self.screen.blit(log_text, (15, footer_y + 10))
    
    def draw_main_view(self):
        """Draw main system view with graphics-first approach"""
        self.draw_header()
        
        system = self.game.star_systems[self.game.current_system]
        
        # Draw central star with glow effect
        star_pos = self.world_to_screen((400, 400))
        glow_size = 35 + int(5 * math.sin(self.pulse))
        for i in range(3, 0, -1):
            alpha_glow = 50 * i
            glow_surf = pygame.Surface((glow_size * 2 * i, glow_size * 2 * i), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (*system.star_color, alpha_glow), 
                             (glow_size * i, glow_size * i), glow_size * i)
            self.screen.blit(glow_surf, (star_pos[0] - glow_size * i, star_pos[1] - glow_size * i))
        
        pygame.draw.circle(self.screen, system.star_color, star_pos, 30)
        pygame.draw.circle(self.screen, (255, 255, 255), star_pos, 30, 2)
        
        # Draw orbits
        for planet_id in system.planets:
            planet = self.game.planets[planet_id]
            orbit_center = self.world_to_screen((400, 400))
            orbit_radius = int(math.sqrt((planet.position[0] - 400)**2 + (planet.position[1] - 400)**2))
            pygame.draw.circle(self.screen, (30, 50, 70), orbit_center, orbit_radius, 1)
        
        # Draw planets with visual indicators
        for planet_id in system.planets:
            planet = self.game.planets[planet_id]
            planet_pos = self.world_to_screen(planet.position)
            color = planet.get_color()
            
            # Planet glow for colonized/special planets
            if planet.colonized or planet.visited_by_colony_ship:
                glow_size = planet.radius + 15
                for i in range(2, 0, -1):
                    alpha = 40 * i
                    glow_surf = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
                    pygame.draw.circle(glow_surf, (*color, alpha), (glow_size, glow_size), glow_size)
                    self.screen.blit(glow_surf, (planet_pos[0] - glow_size, planet_pos[1] - glow_size))
            
            # Planet circle
            pygame.draw.circle(self.screen, color, planet_pos, planet.radius)
            pygame.draw.circle(self.screen, COLOR_WHITE, planet_pos, planet.radius, 2)
            
            # Planet icon/status
            icon = planet.get_icon()
            icon_surf = self.font_medium.render(icon, True, COLOR_WHITE)
            icon_rect = icon_surf.get_rect(center=(planet_pos[0], planet_pos[1] - planet.radius - 20))
            self.screen.blit(icon_surf, icon_rect)
            
            # Show name for scanned/colonized planets
            if planet.scanned or planet.colonized:
                name_surf = self.font_small.render(planet.name, True, COLOR_TEXT)
                name_rect = name_surf.get_rect(center=(planet_pos[0], planet_pos[1] - planet.radius - 40))
                self.screen.blit(name_surf, name_rect)
        
        # Draw ships with larger graphical representation
        for ship in self.game.ships.values():
            if ship.system == self.game.current_system and ship.target_system is None:
                ship_pos = self.world_to_screen(ship.position)
                color = ship.get_color()
                
                # Ship glow effect
                glow_size = 25
                glow_surf = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
                pygame.draw.circle(glow_surf, (*color, 60), (glow_size, glow_size), glow_size)
                self.screen.blit(glow_surf, (ship_pos[0] - glow_size, ship_pos[1] - glow_size))
                
                # Ship icon (larger)
                icon = ship.get_icon_char()
                icon_surf = self.font_large.render(icon, True, color)
                icon_rect = icon_surf.get_rect(center=ship_pos)
                self.screen.blit(icon_surf, icon_rect)
                
                # Health bar (visual only, no text)
                if ship.health < ship.max_health:
                    health_ratio = ship.health / ship.max_health
                    bar_rect = pygame.Rect(ship_pos[0] - 20, ship_pos[1] - 40, 40, 6)
                    draw_progress_bar(self.screen, bar_rect, health_ratio, COLOR_SUCCESS)
                
                # Action indicator
                if ship.scanning_target:
                    # Scanning animation
                    scan_surf = self.font_small.render("📡", True, COLOR_ICON_SCIENCE)
                    self.screen.blit(scan_surf, (ship_pos[0] - 10, ship_pos[1] + 20))
                    # Show progress
                    prog_rect = pygame.Rect(ship_pos[0] - 20, ship_pos[1] + 40, 40, 5)
                    draw_progress_bar(self.screen, prog_rect, ship.scan_progress, COLOR_ICON_SCIENCE)
        
        # Draw enemies
        for enemy in self.game.enemies.values():
            if enemy.system == self.game.current_system:
                enemy_pos = self.world_to_screen(enemy.position)
                
                # Enemy icon with warning color
                pygame.draw.circle(self.screen, COLOR_ENEMY, enemy_pos, 18)
                pygame.draw.circle(self.screen, COLOR_WHITE, enemy_pos, 18, 3)
                
                icon_surf = self.font_medium.render("⚠", True, COLOR_WHITE)
                icon_rect = icon_surf.get_rect(center=enemy_pos)
                self.screen.blit(icon_surf, icon_rect)
        
        # Icon buttons
        for btn in self.icon_buttons:
            btn.draw(self.screen, self.font_large)
        
        self.draw_footer()
    
    def draw_ship_menu(self):
        """Draw ship menu with visual focus"""
        if not self.game.selected_ship_id:
            self.current_view = "main"
            return
        
        ship = self.game.ships.get(self.game.selected_ship_id)
        if not ship:
            self.current_view = "main"
            return
        
        self.draw_header()
        
        # Ship visual card (compact)
        card_rect = pygame.Rect(30, HEADER_HEIGHT + 30, SCREEN_WIDTH - 60, 400)
        card_surf = pygame.Surface((card_rect.width, card_rect.height), pygame.SRCALPHA)
        card_surf.fill((*COLOR_UI_BG[0:3], 220))
        self.screen.blit(card_surf, card_rect)
        pygame.draw.rect(self.screen, COLOR_UI_BORDER, card_rect, 3, border_radius=12)
        
        # Large ship icon
        ship_icon = ship.get_icon_char()
        icon_surf = self.font_huge.render(ship_icon, True, ship.get_color())
        icon_rect = icon_surf.get_rect(center=(SCREEN_WIDTH // 2, HEADER_HEIGHT + 100))
        self.screen.blit(icon_surf, icon_rect)
        
        # Ship name
        name_surf = self.font_large.render(ship.name, True, COLOR_WARNING)
        name_rect = name_surf.get_rect(center=(SCREEN_WIDTH // 2, HEADER_HEIGHT + 170))
        self.screen.blit(name_surf, name_rect)
        
        # Ship type
        type_surf = self.font_medium.render(ship.ship_type.value, True, COLOR_TEXT)
        type_rect = type_surf.get_rect(center=(SCREEN_WIDTH // 2, HEADER_HEIGHT + 205))
        self.screen.blit(type_surf, type_rect)
        
        # Visual status bars (compact)
        y = HEADER_HEIGHT + 250
        
        # Health bar (compact)
        health_label = self.font_small.render("❤", True, COLOR_DANGER)
        self.screen.blit(health_label, (60, y))
        health_rect = pygame.Rect(90, y + 3, SCREEN_WIDTH - 140, 20)
        draw_progress_bar(self.screen, health_rect, ship.health / ship.max_health, COLOR_SUCCESS)
        
        # Fuel bar (compact)
        fuel_label = self.font_small.render("⚡", True, COLOR_ICON_FUEL)
        self.screen.blit(fuel_label, (60, y + 32))
        fuel_rect = pygame.Rect(90, y + 35, SCREEN_WIDTH - 140, 20)
        draw_progress_bar(self.screen, fuel_rect, ship.fuel / ship.max_fuel, COLOR_ICON_FUEL)
        
        # Status indicators (compact)
        if ship.target_system:
            status_surf = self.font_small.render("🚀 Traveling...", True, COLOR_WARNING)
            status_rect = status_surf.get_rect(center=(SCREEN_WIDTH // 2, y + 70))
            self.screen.blit(status_surf, status_rect)
            
            prog_rect = pygame.Rect(60, y + 95, SCREEN_WIDTH - 120, 18)
            draw_progress_bar(self.screen, prog_rect, ship.travel_progress, COLOR_WARNING)
        
        if ship.scanning_target:
            status_surf = self.font_small.render("📡 Scanning...", True, COLOR_ICON_SCIENCE)
            status_rect = status_surf.get_rect(center=(SCREEN_WIDTH // 2, y + 70))
            self.screen.blit(status_surf, status_rect)
            
            prog_rect = pygame.Rect(60, y + 95, SCREEN_WIDTH - 120, 18)
            draw_progress_bar(self.screen, prog_rect, ship.scan_progress, COLOR_ICON_SCIENCE)
        
        # Action buttons
        for btn in self.buttons:
            btn.draw(self.screen, self.font_medium)
        
        # Icon buttons
        for btn in self.icon_buttons:
            btn.draw(self.screen, self.font_large)
        
        self.draw_footer()
    
    def draw_planet_menu(self):
        """Draw planet menu with visual focus"""
        if not self.game.selected_planet_id:
            self.current_view = "main"
            return
        
        planet = self.game.planets.get(self.game.selected_planet_id)
        if not planet:
            self.current_view = "main"
            return
        
        self.draw_header()
        
        # Planet visual card (compact)
        card_rect = pygame.Rect(30, HEADER_HEIGHT + 30, SCREEN_WIDTH - 60, 450)
        card_surf = pygame.Surface((card_rect.width, card_rect.height), pygame.SRCALPHA)
        card_surf.fill((*COLOR_UI_BG[0:3], 220))
        self.screen.blit(card_surf, card_rect)
        pygame.draw.rect(self.screen, COLOR_UI_BORDER, card_rect, 3, border_radius=12)
        
        # Planet visualization (compact)
        planet_center = (SCREEN_WIDTH // 2, HEADER_HEIGHT + 110)
        pygame.draw.circle(self.screen, planet.get_color(), planet_center, 50)
        pygame.draw.circle(self.screen, COLOR_WHITE, planet_center, 50, 3)
        
        # Planet icon
        icon = planet.get_icon()
        icon_surf = self.font_huge.render(icon, True, COLOR_WHITE)
        icon_rect = icon_surf.get_rect(center=planet_center)
        self.screen.blit(icon_surf, icon_rect)
        
        # Planet name
        name_surf = self.font_large.render(planet.name, True, COLOR_WARNING)
        name_rect = name_surf.get_rect(center=(SCREEN_WIDTH // 2, HEADER_HEIGHT + 180))
        self.screen.blit(name_surf, name_rect)
        
        # Status
        y = HEADER_HEIGHT + 220
        if planet.colonized:
            status_surf = self.font_medium.render("✓ COLONIZED", True, COLOR_SUCCESS)
        elif planet.visited_by_colony_ship:
            status_surf = self.font_medium.render("🚀 READY TO COLONIZE", True, COLOR_PLANET_VISITED)
        elif planet.scanned:
            status_surf = self.font_medium.render("📡 SCANNED", True, COLOR_PLANET_SCANNED)
        else:
            status_surf = self.font_medium.render("❓ UNKNOWN", True, COLOR_PLANET_UNCOLONIZED)
        
        status_rect = status_surf.get_rect(center=(SCREEN_WIDTH // 2, y))
        self.screen.blit(status_surf, status_rect)
        
        # Resource indicators (compact)
        if planet.scanned or planet.colonized:
            y += 40
            
            # Resources
            res_icon = self.font_small.render("💰", True, COLOR_ICON_RESOURCE)
            self.screen.blit(res_icon, (70, y))
            res_text = self.font_small.render(str(planet.resources), True, COLOR_TEXT)
            self.screen.blit(res_text, (105, y + 2))
            
            # Deuterium
            deut_icon = self.font_small.render("⚡", True, COLOR_ICON_FUEL)
            self.screen.blit(deut_icon, (SCREEN_WIDTH - 140, y))
            deut_text = self.font_small.render(str(planet.deuterium), True, COLOR_TEXT)
            self.screen.blit(deut_text, (SCREEN_WIDTH - 105, y + 2))
            
            if planet.colonized:
                y += 35
                
                # Population
                pop_icon = self.font_small.render("👥", True, COLOR_SUCCESS)
                self.screen.blit(pop_icon, (70, y))
                pop_text = self.font_small.render(f"{planet.population:,}", True, COLOR_TEXT)
                self.screen.blit(pop_text, (105, y + 2))
                
                # Mining stations
                mine_icon = self.font_small.render("⛏", True, COLOR_WARNING)
                self.screen.blit(mine_icon, (70, y + 30))
                mine_text = self.font_small.render(f"×{planet.mining_stations}", True, COLOR_TEXT)
                self.screen.blit(mine_text, (105, y + 30))
                
                # Defenses
                def_icon = self.font_small.render("🛡", True, COLOR_SUCCESS)
                self.screen.blit(def_icon, (SCREEN_WIDTH - 140, y + 30))
                def_text = self.font_small.render(str(planet.defenses), True, COLOR_TEXT)
                self.screen.blit(def_text, (SCREEN_WIDTH - 105, y + 30))
        
        # Action buttons
        for btn in self.buttons:
            btn.draw(self.screen, self.font_medium)
        
        # Icon buttons
        for btn in self.icon_buttons:
            btn.draw(self.screen, self.font_large)
        
        self.draw_footer()
    
    def draw_galaxy_view(self):
        """Draw galaxy map"""
        self.draw_header()
        
        # Title (compact)
        title = self.font_medium.render("🌌 GALAXY", True, COLOR_WARNING)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, HEADER_HEIGHT + 20))
        self.screen.blit(title, title_rect)
        
        # Draw systems
        for system in self.game.star_systems.values():
            if system.discovered:
                sys_x = int(system.position[0] * 0.7) + 50 + self.camera_offset[0]
                sys_y = int(system.position[1] * 0.7) + HEADER_HEIGHT + 100 + self.camera_offset[1]
                
                # System glow
                glow_size = 35
                glow_surf = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
                pygame.draw.circle(glow_surf, (*system.star_color, 80), (glow_size, glow_size), glow_size)
                self.screen.blit(glow_surf, (sys_x - glow_size, sys_y - glow_size))
                
                # System circle
                pygame.draw.circle(self.screen, system.star_color, (sys_x, sys_y), 28)
                pygame.draw.circle(self.screen, COLOR_WHITE, (sys_x, sys_y), 28, 3)
                
                # System icon
                sys_icon = self.font_medium.render("⭐", True, COLOR_WHITE)
                sys_icon_rect = sys_icon.get_rect(center=(sys_x, sys_y))
                self.screen.blit(sys_icon, sys_icon_rect)
                
                # System name
                name_surf = self.font_small.render(system.name, True, COLOR_TEXT)
                name_rect = name_surf.get_rect(center=(sys_x, sys_y + 45))
                self.screen.blit(name_surf, name_rect)
                
                # Highlight current
                if system.id == self.game.current_system:
                    pygame.draw.circle(self.screen, COLOR_WARNING, (sys_x, sys_y), 35, 4)
        
        # Icon buttons
        for btn in self.icon_buttons:
            btn.draw(self.screen, self.font_large)
        
        self.draw_footer()
    
    def draw_tech_view(self):
        """Draw technology view"""
        self.draw_header()
        
        # Title (compact)
        title = self.font_medium.render("🔬 RESEARCH", True, COLOR_WARNING)
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, HEADER_HEIGHT + 20))
        self.screen.blit(title, title_rect)
        
        # Tech list
        y = HEADER_HEIGHT + 65
        tech_icons = {
            TechType.WEAPONS: "⚔",
            TechType.SHIELDS: "🛡",
            TechType.ENGINES: "🚀",
            TechType.SCANNERS: "📡",
            TechType.HYPERDRIVE: "⚡",
            TechType.MINING: "⛏",
            TechType.TELEPORT: "🌀",
        }
        
        for tech_type in TechType:
            current_level = getattr(self.game.tech, tech_type.name.lower())
            cost = self.game.tech.get_cost(tech_type)
            
            # Tech card (compact)
            card_rect = pygame.Rect(30, y, SCREEN_WIDTH - 60, 60)
            card_surf = pygame.Surface((card_rect.width, card_rect.height), pygame.SRCALPHA)
            card_surf.fill((*COLOR_UI_BG[0:3], 200))
            self.screen.blit(card_surf, card_rect)
            pygame.draw.rect(self.screen, COLOR_UI_BORDER, card_rect, 2, border_radius=8)
            
            # Tech icon
            icon = tech_icons.get(tech_type, "⚙")
            icon_surf = self.font_medium.render(icon, True, COLOR_WARNING)
            self.screen.blit(icon_surf, (45, y + 12))
            
            # Tech name and level
            name_surf = self.font_small.render(f"{tech_type.value}", True, COLOR_TEXT)
            self.screen.blit(name_surf, (85, y + 10))
            
            level_surf = self.font_small.render(f"Lv {current_level}", True, COLOR_SUCCESS)
            self.screen.blit(level_surf, (85, y + 32))
            
            # Upgrade button (compact)
            can_afford = self.game.resources >= cost
            btn_color = COLOR_SUCCESS if can_afford else (60, 60, 60)
            btn_rect = pygame.Rect(SCREEN_WIDTH - 140, y + 7, 100, 46)
            pygame.draw.rect(self.screen, btn_color, btn_rect, border_radius=6)
            pygame.draw.rect(self.screen, COLOR_UI_BORDER, btn_rect, 2, border_radius=6)
            
            # Upgrade icon and cost
            up_icon = self.font_small.render("↑", True, COLOR_WHITE if can_afford else (100, 100, 100))
            up_rect = up_icon.get_rect(center=(btn_rect.centerx, btn_rect.centery - 7))
            self.screen.blit(up_icon, up_rect)
            
            cost_surf = self.font_small.render(str(cost), True, COLOR_WHITE if can_afford else (100, 100, 100))
            cost_rect = cost_surf.get_rect(center=(btn_rect.centerx, btn_rect.centery + 10))
            self.screen.blit(cost_surf, cost_rect)
            
            y += 70
        
        # Icon buttons
        for btn in self.icon_buttons:
            btn.draw(self.screen, self.font_large)
        
        self.draw_footer()
    
    # ==================== UI SETUP ====================
    
    def setup_main_view_ui(self):
        """Setup main view UI"""
        self.buttons = []
        self.icon_buttons = []
        
        # Icon buttons at bottom (compact)
        btn_size = 60
        spacing = 15
        num_buttons = 4
        total_width = num_buttons * btn_size + (num_buttons - 1) * spacing
        start_x = (SCREEN_WIDTH - total_width) // 2
        btn_y = SCREEN_HEIGHT - FOOTER_HEIGHT - btn_size - 10
        
        x = start_x
        self.icon_buttons.append(IconButton(
            pygame.Rect(x, btn_y, btn_size, btn_size),
            "🌌",
            COLOR_BUTTON,
            lambda: self.switch_view("galaxy")
        ))
        
        x += btn_size + spacing
        self.icon_buttons.append(IconButton(
            pygame.Rect(x, btn_y, btn_size, btn_size),
            "🔬",
            COLOR_BUTTON,
            lambda: self.switch_view("tech")
        ))
        
        x += btn_size + spacing
        self.icon_buttons.append(IconButton(
            pygame.Rect(x, btn_y, btn_size, btn_size),
            "💾",
            COLOR_BUTTON,
            self.save_game_action
        ))
        
        x += btn_size + spacing
        self.icon_buttons.append(IconButton(
            pygame.Rect(x, btn_y, btn_size, btn_size),
            "✕",
            COLOR_DANGER,
            self.quit_game
        ))
    
    def setup_ship_menu_ui(self):
        """Setup ship menu UI"""
        self.buttons = []
        self.icon_buttons = []
        
        ship = self.game.ships[self.game.selected_ship_id]
        
        # Action buttons (compact for 5.3" screen)
        btn_width = SCREEN_WIDTH - 100
        btn_height = 55
        x = 50
        y = HEADER_HEIGHT + 470
        spacing = 12
        
        if ship.can_scan() and not ship.scanning_target:
            self.buttons.append(Button(
                pygame.Rect(x, y, btn_width, btn_height),
                "📡 Scan Planet",
                COLOR_BUTTON,
                self.scan_planet_action
            ))
            y += btn_height + spacing
        
        if not ship.target_system:
            self.buttons.append(Button(
                pygame.Rect(x, y, btn_width, btn_height),
                "🚀 Travel",
                COLOR_BUTTON,
                self.travel_action
            ))
            y += btn_height + spacing
        
        if ship.is_combat_capable() and len(self.game.enemies) > 0:
            self.buttons.append(Button(
                pygame.Rect(x, y, btn_width, btn_height),
                "⚔ Attack Enemy",
                COLOR_DANGER,
                self.engage_enemy_action
            ))
            y += btn_height + spacing
        
        # Back to map button (compact)
        btn_width_back = 180
        btn_height_back = 55
        back_y = SCREEN_HEIGHT - FOOTER_HEIGHT - btn_height_back - 10
        self.buttons.append(Button(
            pygame.Rect((SCREEN_WIDTH - btn_width_back) // 2, back_y, btn_width_back, btn_height_back),
            "⬅ Back to Map",
            COLOR_BUTTON,
            lambda: self.switch_view("main")
        ))
    
    def setup_planet_menu_ui(self):
        """Setup planet menu UI"""
        self.buttons = []
        self.icon_buttons = []
        
        planet = self.game.planets[self.game.selected_planet_id]
        
        btn_width = SCREEN_WIDTH - 100
        btn_height = 55
        x = 50
        y = HEADER_HEIGHT + 520
        spacing = 12
        
        # Colonize button (only if visited by colony ship)
        if not planet.colonized and planet.visited_by_colony_ship:
            self.buttons.append(Button(
                pygame.Rect(x, y, btn_width, btn_height),
                "🌍 Colonize (500💰)",
                COLOR_SUCCESS,
                self.colonize_planet_action
            ))
            y += btn_height + spacing
        
        if planet.colonized and planet.resources > 0:
            self.buttons.append(Button(
                pygame.Rect(x, y, btn_width, btn_height),
                "⛏ Build Mine (300💰)",
                COLOR_BUTTON,
                self.build_mining_station_action
            ))
            y += btn_height + spacing
        
        if planet.colonized:
            self.buttons.append(Button(
                pygame.Rect(x, y, btn_width, btn_height),
                "🛡 Build Defense (200💰)",
                COLOR_BUTTON,
                self.build_defenses_action
            ))
            y += btn_height + spacing
        
        # Back to map button (compact)
        btn_width_back = 180
        btn_height_back = 55
        back_y = SCREEN_HEIGHT - FOOTER_HEIGHT - btn_height_back - 10
        self.buttons.append(Button(
            pygame.Rect((SCREEN_WIDTH - btn_width_back) // 2, back_y, btn_width_back, btn_height_back),
            "⬅ Back to Map",
            COLOR_BUTTON,
            lambda: self.switch_view("main")
        ))
    
    def setup_galaxy_view_ui(self):
        """Setup galaxy view UI"""
        self.buttons = []
        self.icon_buttons = []
        
        # Back to map button (compact)
        btn_width = 180
        btn_height = 55
        back_y = SCREEN_HEIGHT - FOOTER_HEIGHT - btn_height - 10
        self.buttons.append(Button(
            pygame.Rect((SCREEN_WIDTH - btn_width) // 2, back_y, btn_width, btn_height),
            "⬅ Back to Map",
            COLOR_BUTTON,
            lambda: self.switch_view("main")
        ))
    
    def setup_tech_view_ui(self):
        """Setup tech view UI"""
        self.buttons = []
        self.icon_buttons = []
        
        # Back to map button (compact)
        btn_width = 180
        btn_height = 55
        back_y = SCREEN_HEIGHT - FOOTER_HEIGHT - btn_height - 10
        self.buttons.append(Button(
            pygame.Rect((SCREEN_WIDTH - btn_width) // 2, back_y, btn_width, btn_height),
            "⬅ Back to Map",
            COLOR_BUTTON,
            lambda: self.switch_view("main")
        ))
        
        # Add clickable tech upgrade buttons
        y = HEADER_HEIGHT + 65
        for tech_type in TechType:
            cost = self.game.tech.get_cost(tech_type)
            btn_rect = pygame.Rect(SCREEN_WIDTH - 140, y + 7, 100, 46)
            
            can_afford = self.game.resources >= cost
            if can_afford:
                self.buttons.append(Button(
                    btn_rect,
                    "",  # Visual only
                    COLOR_SUCCESS,
                    lambda t=tech_type: self.upgrade_tech_action(t)
                ))
            y += 70
    
    # ==================== ACTIONS ====================
    
    def switch_view(self, view: str):
        """Switch view"""
        self.current_view = view
        self.dragging = False
        
        if view == "main":
            self.setup_main_view_ui()
        elif view == "galaxy":
            self.setup_galaxy_view_ui()
        elif view == "tech":
            self.setup_tech_view_ui()
    
    def save_game_action(self):
        """Save game"""
        if save_game(self.game):
            self.game.add_log("💾 Game saved")
        else:
            self.game.add_log("❌ Save failed")
    
    def quit_game(self):
        """Quit"""
        self.running = False
    
    def scan_planet_action(self):
        """Scan planet"""
        ship = self.game.ships[self.game.selected_ship_id]
        
        system = self.game.star_systems[ship.system]
        unscanned = [self.game.planets[pid] for pid in system.planets
                    if not self.game.planets[pid].scanned]
        
        if not unscanned:
            self.game.add_log("📡 All planets scanned")
            return
        
        nearest = min(unscanned, key=lambda p: 
                     math.sqrt((p.position[0] - ship.position[0])**2 + 
                              (p.position[1] - ship.position[1])**2))
        
        ship.scanning_target = nearest.id
        ship.scan_start_time = time.time()
        ship.scan_progress = 0.0
        self.game.add_log(f"📡 Scanning {nearest.name}")
        self.current_view = "main"
        self.setup_main_view_ui()
    
    def travel_action(self):
        """Travel to system"""
        ship = self.game.ships[self.game.selected_ship_id]
        
        other_systems = [s for s in self.game.star_systems.values() 
                        if s.discovered and s.id != ship.system]
        
        if not other_systems:
            self.game.add_log("❌ No other systems")
            return
        
        target_system = other_systems[0]
        
        travel_time = calculate_travel_time(self.game, ship.system, target_system.id)
        fuel_cost = calculate_fuel_cost(self.game, ship.system, target_system.id)
        
        if ship.fuel < fuel_cost:
            self.game.add_log(f"❌ Need {fuel_cost} fuel")
            return
        
        ship.fuel -= fuel_cost
        ship.target_system = target_system.id
        ship.travel_start_time = time.time()
        ship.travel_duration = travel_time
        ship.travel_progress = 0.0
        
        self.game.add_log(f"🚀 Going to {target_system.name}")
        self.current_view = "main"
        self.setup_main_view_ui()
    
    def engage_enemy_action(self):
        """Engage enemy"""
        ship = self.game.ships[self.game.selected_ship_id]
        
        enemies_here = [e for e in self.game.enemies.values() if e.system == ship.system]
        
        if not enemies_here:
            self.game.add_log("❌ No enemies here")
            return
        
        enemy = enemies_here[0]
        ship.combat_target = enemy.id
        self.game.add_log(f"⚔ Attacking {enemy.name}!")
        self.current_view = "main"
        self.setup_main_view_ui()
    
    def colonize_planet_action(self):
        """Colonize planet (only if visited by colony ship)"""
        planet = self.game.planets[self.game.selected_planet_id]
        
        if not planet.visited_by_colony_ship:
            self.game.add_log("❌ Need colony ship to visit first!")
            return
        
        if self.game.resources < 500:
            self.game.add_log("❌ Need 500 resources")
            return
        
        self.game.resources -= 500
        planet.colonized = True
        planet.population = 10000
        self.game.add_log(f"🌍 Colonized {planet.name}!")
        
        self.current_view = "main"
        self.setup_main_view_ui()
    
    def build_mining_station_action(self):
        """Build mining station"""
        planet = self.game.planets[self.game.selected_planet_id]
        
        if self.game.resources < 300:
            self.game.add_log("❌ Need 300 resources")
            return
        
        self.game.resources -= 300
        planet.mining_stations += 1
        self.game.add_log(f"⛏ Built mine on {planet.name}")
        
        self.setup_planet_menu_ui()
    
    def build_defenses_action(self):
        """Build defenses"""
        planet = self.game.planets[self.game.selected_planet_id]
        
        if self.game.resources < 200:
            self.game.add_log("❌ Need 200 resources")
            return
        
        self.game.resources -= 200
        planet.defenses += 10
        self.game.add_log(f"🛡 Built defenses (+10)")
        
        self.setup_planet_menu_ui()
    
    def upgrade_tech_action(self, tech_type: TechType):
        """Upgrade technology"""
        cost = self.game.tech.get_cost(tech_type)
        
        if self.game.resources < cost:
            self.game.add_log(f"❌ Need {cost} resources")
            return
        
        self.game.resources -= cost
        current_level = getattr(self.game.tech, tech_type.name.lower())
        setattr(self.game.tech, tech_type.name.lower(), current_level + 1)
        
        self.game.add_log(f"🔬 {tech_type.value} Lv{current_level + 1}")
        
        self.setup_tech_view_ui()


# ==================== MAIN ====================

def main():
    """Main entry point"""
    game = SpaceCommander3()
    game.run()


if __name__ == "__main__":
    main()
