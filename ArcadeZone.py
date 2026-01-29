#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Arcade Zone - Desktop Game Platform
Template for gameplay interface and interactive tasks.
Snake, Memory Match, Coin Clicker, Color Rush; SQLite progress; daily tasks; game store.
"""

import pygame
import random
import sqlite3
import json
import os
import sys
import math
import time
import threading
import requests
from pathlib import Path
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple

# Windows console encoding for standalone runs
if sys.platform == 'win32':
    try:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        elif hasattr(sys.stdout, 'buffer'):
            import io
            sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
            sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except Exception:
        pass

# Initialize Pygame
pygame.init()
pygame.mixer.init()

# Screen Setup
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60

# Colors
COLORS = {
    'bg_dark': (15, 23, 42),
    'bg_light': (30, 41, 59),
    'primary': (99, 102, 241),
    'secondary': (168, 85, 247),
    'accent': (236, 72, 153),
    'success': (34, 197, 94),
    'warning': (251, 191, 36),
    'danger': (239, 68, 68),
    'white': (255, 255, 255),
    'gray': (148, 163, 184),
    'gold': (250, 204, 21)
}

class Particle:
    def __init__(self, x, y, color, velocity, lifetime):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = random.randint(3, 6)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1  # Gravity
        self.lifetime -= 1
        self.size = max(1, self.size - 0.1)

    def draw(self, surface):
        alpha = int(255 * (self.lifetime / self.max_lifetime))
        color = (*self.color[:3], alpha)
        s = pygame.Surface((self.size*2, self.size*2), pygame.SRCALPHA)
        pygame.draw.circle(s, color, (self.size, self.size), self.size)
        surface.blit(s, (int(self.x - self.size), int(self.y - self.size)))

class ParticleSystem:
    def __init__(self):
        self.particles: List[Particle] = []

    def spawn_burst(self, x, y, color, count=10):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 6)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            self.particles.append(Particle(x, y, color, (vx, vy), random.randint(30, 60)))

    def update_and_draw(self, surface):
        for particle in self.particles[:]:
            particle.update()
            particle.draw(surface)
            if particle.lifetime <= 0:
                self.particles.remove(particle)

class Database:
    def __init__(self):
        db_dir = Path(__file__).resolve().parent / "AppData" / "arcade"
        db_dir.mkdir(parents=True, exist_ok=True)
        db_path = db_dir / "game_arcade.db"
        self.conn = sqlite3.connect(str(db_path))
        self.cursor = self.conn.cursor()
        self.init_tables()

    def init_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT UNIQUE,
                coins INTEGER DEFAULT 0,
                xp INTEGER DEFAULT 0,
                level INTEGER DEFAULT 1,
                games_played INTEGER DEFAULT 0,
                high_score INTEGER DEFAULT 0,
                last_login TEXT,
                theme TEXT DEFAULT 'default'
            )
        ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY,
                user_id INTEGER,
                task_type TEXT,
                description TEXT,
                reward_coins INTEGER,
                reward_xp INTEGER,
                completed BOOLEAN DEFAULT 0,
                progress INTEGER DEFAULT 0,
                target INTEGER,
                date_created TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS unlocked_games (
                id INTEGER PRIMARY KEY,
                user_id INTEGER,
                game_id TEXT,
                unlocked_date TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY,
                user_id INTEGER,
                item_type TEXT,
                item_name TEXT,
                quantity INTEGER DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')

        self.conn.commit()

    def get_or_create_user(self, username="Player"):
        self.cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = self.cursor.fetchone()

        if not user:
            self.cursor.execute('''
                INSERT INTO users (username, last_login)
                VALUES (?, ?)
            ''', (username, datetime.now().isoformat()))
            self.conn.commit()
            return self.get_user(username)

        # Update last login
        self.cursor.execute('UPDATE users SET last_login = ? WHERE username = ?',
                          (datetime.now().isoformat(), username))
        self.conn.commit()
        return user

    def update_stats(self, username, coins=0, xp=0, games_played=0, high_score=None):
        user = self.get_user(username)
        if not user:
            return

        new_coins = user[2] + coins
        new_xp = user[3] + xp
        new_level = (new_xp // 1000) + 1
        new_games = user[5] + games_played

        updates = [new_coins, new_xp, new_level, new_games]

        if high_score and (user[6] is None or high_score > user[6]):
            self.cursor.execute('''
                UPDATE users SET coins=?, xp=?, level=?, games_played=?, high_score=?
                WHERE username=?
            ''', (*updates, high_score, username))
        else:
            self.cursor.execute('''
                UPDATE users SET coins=?, xp=?, level=?, games_played=?
                WHERE username=?
            ''', (*updates, username))

        self.conn.commit()
        return new_level > user[4]  # Return True if leveled up

    def get_user(self, username):
        self.cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        return self.cursor.fetchone()

    def get_daily_tasks(self, user_id):
        today = datetime.now().date().isoformat()
        self.cursor.execute('''
            SELECT * FROM tasks
            WHERE user_id = ? AND date_created LIKE ? AND completed = 0
        ''', (user_id, f'{today}%'))
        tasks = self.cursor.fetchall()

        if not tasks:
            # Generate new daily tasks
            tasks = self.generate_daily_tasks(user_id)

        return tasks

    def generate_daily_tasks(self, user_id):
        task_templates = [
            ('play_games', 'Play 3 different games', 50, 100, 3),
            ('score_points', 'Score 1000 points total', 75, 150, 1000),
            ('win_streak', 'Win 2 games in a row', 100, 200, 2),
            ('coin_collector', 'Collect 200 coins', 50, 100, 200),
            ('master_game', 'Get a high score in any game', 150, 300, 1)
        ]

        created_tasks = []
        for i, (task_type, desc, coins, xp, target) in enumerate(random.sample(task_templates, 3)):
            self.cursor.execute('''
                INSERT INTO tasks (user_id, task_type, description, reward_coins, reward_xp, target, date_created)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, task_type, desc, coins, xp, target, datetime.now().isoformat()))
            created_tasks.append((self.cursor.lastrowid, user_id, task_type, desc, coins, xp, 0, 0, target))

        self.conn.commit()
        return created_tasks

    def update_task_progress(self, user_id, task_type, progress_add):
        self.cursor.execute('''
            UPDATE tasks SET progress = progress + ?
            WHERE user_id = ? AND task_type = ? AND completed = 0
        ''', (progress_add, user_id, task_type))

        # Check for completions
        self.cursor.execute('''
            SELECT * FROM tasks
            WHERE user_id = ? AND task_type = ? AND completed = 0 AND progress >= target
        ''', (user_id, task_type))

        completed = self.cursor.fetchall()
        for task in completed:
            self.cursor.execute('UPDATE tasks SET completed = 1 WHERE id = ?', (task[0],))
            # Give rewards
            user = self.get_user_by_id(user_id)
            if user:
                self.update_stats(user[1], coins=task[4], xp=task[5])

        self.conn.commit()
        return len(completed) > 0

    def get_user_by_id(self, user_id):
        self.cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        return self.cursor.fetchone()

    def unlock_game(self, user_id, game_id):
        self.cursor.execute('''
            INSERT OR IGNORE INTO unlocked_games (user_id, game_id, unlocked_date)
            VALUES (?, ?, ?)
        ''', (user_id, game_id, datetime.now().isoformat()))
        self.conn.commit()

# Base Game Class
class BaseGame:
    def __init__(self, title: str, game_id: str, cost: int = 0):
        self.title = title
        self.game_id = game_id
        self.cost = cost
        self.score = 0
        self.high_score = 0
        self.game_over = False
        self.paused = False
        self.particles = ParticleSystem()
        self.last_time = time.time()

    def handle_event(self, event):
        pass

    def update(self):
        pass

    def draw(self, surface):
        pass

    def reset(self):
        self.score = 0
        self.game_over = False
        self.paused = False

    def get_rewards(self):
        """Return (coins, xp) earned"""
        coins = self.score // 10
        xp = self.score // 5
        return coins, xp

# Snake Game
class SnakeGame(BaseGame):
    def __init__(self):
        super().__init__("Neon Snake", "snake", 0)
        self.grid_size = 20
        self.cell_size = 30
        self.grid_width = 20
        self.grid_height = 15
        self.snake = [(10, 7), (9, 7), (8, 7)]
        self.direction = (1, 0)
        self.next_direction = (1, 0)
        self.food = self.spawn_food()
        self.move_timer = 0
        self.move_delay = 0.1
        self.power_up = None
        self.power_up_timer = 0
        self.golden = False

    def spawn_food(self):
        while True:
            pos = (random.randint(0, self.grid_width-1), random.randint(0, self.grid_height-1))
            if pos not in self.snake:
                return pos

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w) and self.direction[1] == 0:
                self.next_direction = (0, -1)
            elif event.key in (pygame.K_DOWN, pygame.K_s) and self.direction[1] == 0:
                self.next_direction = (0, 1)
            elif event.key in (pygame.K_LEFT, pygame.K_a) and self.direction[0] == 0:
                self.next_direction = (-1, 0)
            elif event.key in (pygame.K_RIGHT, pygame.K_d) and self.direction[0] == 0:
                self.next_direction = (1, 0)
            elif event.key == pygame.K_SPACE and self.game_over:
                self.reset()

    def update(self):
        if self.game_over or self.paused:
            return

        current_time = time.time()
        if current_time - self.move_timer < self.move_delay:
            return

        self.move_timer = current_time
        self.direction = self.next_direction

        # Move snake
        head = (self.snake[0][0] + self.direction[0], self.snake[0][1] + self.direction[1])

        # Check collisions
        if (head[0] < 0 or head[0] >= self.grid_width or
            head[1] < 0 or head[1] >= self.grid_height or
            head in self.snake):
            self.game_over = True
            if self.score > self.high_score:
                self.high_score = self.score
            return

        self.snake.insert(0, head)

        # Check food
        if head == self.food:
            self.score += 100 if self.golden else 10
            self.particles.spawn_burst(
                100 + head[0] * self.cell_size,
                100 + head[1] * self.cell_size,
                COLORS['gold'] if self.golden else COLORS['success']
            )
            self.food = self.spawn_food()

            # Random power-up
            if random.random() < 0.1:
                self.power_up = random.choice(['speed', 'points', 'shrink'])
                self.power_up_timer = 5
        else:
            self.snake.pop()

        self.particles.update_and_draw(pygame.display.get_surface())

    def draw(self, surface):
        offset_x = (SCREEN_WIDTH - (self.grid_width * self.cell_size)) // 2
        offset_y = (SCREEN_HEIGHT - (self.grid_height * self.cell_size)) // 2

        # Draw grid background
        for x in range(self.grid_width):
            for y in range(self.grid_height):
                color = (30, 41, 59) if (x + y) % 2 == 0 else (15, 23, 42)
                rect = pygame.Rect(offset_x + x*self.cell_size, offset_y + y*self.cell_size,
                                 self.cell_size-1, self.cell_size-1)
                pygame.draw.rect(surface, color, rect)

        # Draw snake
        for i, segment in enumerate(self.snake):
            color = COLORS['success'] if i == 0 else (34, 197, 94)
            rect = pygame.Rect(offset_x + segment[0]*self.cell_size + 2,
                             offset_y + segment[1]*self.cell_size + 2,
                             self.cell_size-4, self.cell_size-4)
            pygame.draw.rect(surface, color, rect)

        # Draw food
        food_rect = pygame.Rect(offset_x + self.food[0]*self.cell_size + 4,
                               offset_y + self.food[1]*self.cell_size + 4,
                               self.cell_size-8, self.cell_size-8)
        pygame.draw.rect(surface, COLORS['danger'], food_rect)

        # Draw particles
        self.particles.update_and_draw(surface)

        # UI
        font = pygame.font.Font(None, 36)
        score_text = font.render(f'Score: {self.score}', True, COLORS['white'])
        surface.blit(score_text, (20, 20))

        if self.game_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(200)
            overlay.fill((0, 0, 0))
            surface.blit(overlay, (0, 0))

            game_over_font = pygame.font.Font(None, 74)
            text = game_over_font.render('Game Over!', True, COLORS['danger'])
            text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50))
            surface.blit(text, text_rect)

            restart_font = pygame.font.Font(None, 36)
            restart_text = restart_font.render('Press SPACE to restart', True, COLORS['white'])
            restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50))
            surface.blit(restart_text, restart_rect)

# Memory Match Game
class MemoryGame(BaseGame):
    def __init__(self):
        super().__init__("Memory Match", "memory", 0)
        self.grid_size = 4
        self.cards = []
        self.flipped = []
        self.matched = []
        self.matches = 0
        self.attempts = 0
        self.load_cards()
        self.card_width = 100
        self.card_height = 140
        self.spacing = 20

    def load_cards(self):
        icons = ['★', '♦', '♠', '♥', '♣', '▲', '●', '■']
        pairs = icons * 2
        random.shuffle(pairs)
        self.cards = pairs

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and not self.game_over:
            if len(self.flipped) < 2:
                mouse_pos = pygame.mouse.get_pos()
                offset_x = (SCREEN_WIDTH - (self.grid_size * (self.card_width + self.spacing))) // 2
                offset_y = (SCREEN_HEIGHT - (self.grid_size * (self.card_height + self.spacing))) // 2

                for i in range(len(self.cards)):
                    row = i // self.grid_size
                    col = i % self.grid_size
                    x = offset_x + col * (self.card_width + self.spacing)
                    y = offset_y + row * (self.card_height + self.spacing)

                    rect = pygame.Rect(x, y, self.card_width, self.card_height)
                    if rect.collidepoint(mouse_pos) and i not in self.flipped and i not in self.matched:
                        self.flipped.append(i)
                        self.score += 5

        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE and self.game_over:
            self.reset()

    def update(self):
        if len(self.flipped) == 2:
            i1, i2 = self.flipped
            if self.cards[i1] == self.cards[i2]:
                self.matched.extend(self.flipped)
                self.flipped = []
                self.matches += 1
                self.score += 50
                self.particles.spawn_burst(SCREEN_WIDTH//2, SCREEN_HEIGHT//2, COLORS['gold'], 20)

                if len(self.matched) == len(self.cards):
                    self.game_over = True
                    self.score += 200  # Completion bonus
                    if self.score > self.high_score:
                        self.high_score = self.score
            else:
                pygame.time.delay(500)
                self.flipped = []
                self.attempts += 1

        self.particles.update_and_draw(pygame.display.get_surface())

    def draw(self, surface):
        offset_x = (SCREEN_WIDTH - (self.grid_size * (self.card_width + self.spacing))) // 2
        offset_y = (SCREEN_HEIGHT - (self.grid_size * (self.card_height + self.spacing))) // 2

        for i, card in enumerate(self.cards):
            row = i // self.grid_size
            col = i % self.grid_size
            x = offset_x + col * (self.card_width + self.spacing)
            y = offset_y + row * (self.card_height + self.spacing)

            rect = pygame.Rect(x, y, self.card_width, self.card_height)

            if i in self.matched or i in self.flipped:
                color = COLORS['success'] if i in self.matched else COLORS['primary']
                pygame.draw.rect(surface, color, rect, border_radius=10)
                font = pygame.font.Font(None, 48)
                text = font.render(card, True, COLORS['white'])
                text_rect = text.get_rect(center=rect.center)
                surface.blit(text, text_rect)
            else:
                pygame.draw.rect(surface, COLORS['bg_light'], rect, border_radius=10)
                # Card back pattern
                pygame.draw.line(surface, COLORS['primary'], (x+20, y+20), (x+self.card_width-20, y+self.card_height-20), 2)
                pygame.draw.line(surface, COLORS['primary'], (x+self.card_width-20, y+20), (x+20, y+self.card_height-20), 2)

        # UI
        font = pygame.font.Font(None, 36)
        score_text = font.render(f'Score: {self.score} | Matches: {self.matches}/8', True, COLORS['white'])
        surface.blit(score_text, (20, 20))

        if self.game_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(200)
            overlay.fill((0, 0, 0))
            surface.blit(overlay, (0, 0))

            win_font = pygame.font.Font(None, 74)
            text = win_font.render('You Won!', True, COLORS['success'])
            text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50))
            surface.blit(text, text_rect)

# Clicker Game
class ClickerGame(BaseGame):
    def __init__(self):
        super().__init__("Coin Clicker", "clicker", 0)
        self.coins_per_click = 1
        self.auto_clickers = 0
        self.multiplier = 1
        self.click_animations = []
        self.buttons = [
            {'text': '+1 Auto Clicker (50 coins)', 'cost': 50, 'action': 'auto', 'y': 550},
            {'text': 'x2 Multiplier (200 coins)', 'cost': 200, 'action': 'multiplier', 'y': 600},
            {'text': '+5 Per Click (100 coins)', 'cost': 100, 'action': 'power', 'y': 650}
        ]

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE and self.game_over:
                self.reset()
            return
        if event.type == pygame.MOUSEBUTTONDOWN:
            mouse_pos = pygame.mouse.get_pos()

            # Check click on coin
            coin_rect = pygame.Rect(SCREEN_WIDTH//2 - 75, SCREEN_HEIGHT//2 - 75, 150, 150)
            if coin_rect.collidepoint(mouse_pos):
                added = self.coins_per_click * self.multiplier
                self.score += added
                self.click_animations.append({
                    'pos': mouse_pos,
                    'text': f'+{added}',
                    'alpha': 255,
                    'time': time.time()
                })
                self.particles.spawn_burst(mouse_pos[0], mouse_pos[1], COLORS['gold'], 10)

            # Check upgrade buttons
            for button in self.buttons:
                btn_rect = pygame.Rect(SCREEN_WIDTH - 350, button['y'], 300, 40)
                if btn_rect.collidepoint(mouse_pos) and self.score >= button['cost']:
                    self.score -= button['cost']
                    button['cost'] = int(button['cost'] * 1.5)

                    if button['action'] == 'auto':
                        self.auto_clickers += 1
                    elif button['action'] == 'multiplier':
                        self.multiplier *= 2
                    elif button['action'] == 'power':
                        self.coins_per_click += 5

    def update(self):
        current_time = time.time()

        # Auto clickers
        if current_time - self.last_time > 1:
            self.score += self.auto_clickers * self.multiplier
            self.last_time = current_time

        # Animation cleanup
        for anim in self.click_animations[:]:
            if current_time - anim['time'] > 1:
                self.click_animations.remove(anim)
            else:
                anim['alpha'] = max(0, 255 - int((current_time - anim['time']) * 255))

        self.particles.update_and_draw(pygame.display.get_surface())

    def draw(self, surface):
        # Draw big coin
        coin_x, coin_y = SCREEN_WIDTH//2, SCREEN_HEIGHT//2
        coin_color = COLORS['gold']

        # Coin shadow
        pygame.draw.ellipse(surface, (0, 0, 0, 50),
                           (coin_x - 70, coin_y + 60, 140, 30))
        # Coin body
        pygame.draw.circle(surface, coin_color, (coin_x, coin_y), 75)
        pygame.draw.circle(surface, (250, 204, 21), (coin_x, coin_y), 65)
        pygame.draw.circle(surface, COLORS['gold'], (coin_x, coin_y), 55)

        # Coin text
        font = pygame.font.Font(None, 72)
        text = font.render('$', True, (250, 204, 21))
        text_rect = text.get_rect(center=(coin_x, coin_y))
        surface.blit(text, text_rect)

        # Click animations
        for anim in self.click_animations:
            font = pygame.font.Font(None, 48)
            text = font.render(anim['text'], True, COLORS['gold'])
            text.set_alpha(anim['alpha'])
            surface.blit(text, anim['pos'])

        # Stats
        font = pygame.font.Font(None, 36)
        stats_text = [
            f'Coins: {int(self.score)}',
            f'Per Click: {self.coins_per_click * self.multiplier}',
            f'Auto Clickers: {self.auto_clickers}',
            f'Multiplier: x{self.multiplier}'
        ]

        for i, text in enumerate(stats_text):
            rendered = font.render(text, True, COLORS['white'])
            surface.blit(rendered, (20, 20 + i*40))

        # Upgrade buttons
        btn_font = pygame.font.Font(None, 28)
        for button in self.buttons:
            btn_rect = pygame.Rect(SCREEN_WIDTH - 350, button['y'], 300, 40)
            color = COLORS['success'] if self.score >= button['cost'] else COLORS['danger']
            pygame.draw.rect(surface, color, btn_rect, border_radius=8)
            text = btn_font.render(button['text'], True, COLORS['white'])
            text_rect = text.get_rect(center=btn_rect.center)
            surface.blit(text, text_rect)

# Color Match Game (Stroop Effect)
class ColorMatchGame(BaseGame):
    def __init__(self):
        super().__init__("Color Rush", "color_match", 100)  # Locked by default
        self.colors = [
            ('Red', COLORS['danger']),
            ('Blue', COLORS['primary']),
            ('Green', COLORS['success']),
            ('Yellow', COLORS['warning']),
            ('Purple', COLORS['secondary'])
        ]
        self.current_word = None
        self.current_color = None
        self.time_left = 30
        self.last_update = time.time()
        self.buttons = []
        self.generate_round()

    def generate_round(self):
        word, _ = random.choice(self.colors)
        color = random.choice(self.colors)[1]
        self.current_word = word
        self.current_color = color

        # Create buttons
        self.buttons = []
        btn_width = 150
        start_x = (SCREEN_WIDTH - (len(self.colors) * (btn_width + 20))) // 2

        for i, (name, color_val) in enumerate(self.colors):
            rect = pygame.Rect(start_x + i*(btn_width + 20), 500, btn_width, 60)
            self.buttons.append({'rect': rect, 'color_name': name, 'color_val': color_val})

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and not self.game_over:
            mouse_pos = pygame.mouse.get_pos()

            for btn in self.buttons:
                if btn['rect'].collidepoint(mouse_pos):
                    if btn['color_val'] == self.current_color:
                        self.score += 100
                        self.time_left = min(30, self.time_left + 2)  # Time bonus
                        self.particles.spawn_burst(btn['rect'].centerx, btn['rect'].centery,
                                                 COLORS['success'], 15)
                    else:
                        self.score = max(0, self.score - 50)
                        self.time_left -= 3
                    self.generate_round()
                    break

        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE and self.game_over:
            self.reset()

    def update(self):
        if self.game_over:
            return

        current_time = time.time()
        if current_time - self.last_update >= 1:
            self.time_left -= 1
            self.last_update = current_time

            if self.time_left <= 0:
                self.game_over = True
                if self.score > self.high_score:
                    self.high_score = self.score

        self.particles.update_and_draw(pygame.display.get_surface())

    def draw(self, surface):
        if not self.current_word:
            return

        # Word display
        font = pygame.font.Font(None, 120)
        text = font.render(self.current_word, True, self.current_color)
        text_rect = text.get_rect(center=(SCREEN_WIDTH//2, 250))
        surface.blit(text, text_rect)

        # Timer bar
        bar_width = 400
        bar_height = 20
        fill_width = (self.time_left / 30) * bar_width
        bar_rect = pygame.Rect((SCREEN_WIDTH - bar_width)//2, 350, bar_width, bar_height)
        fill_rect = pygame.Rect((SCREEN_WIDTH - bar_width)//2, 350, fill_width, bar_height)

        pygame.draw.rect(surface, COLORS['bg_light'], bar_rect, border_radius=10)
        color = COLORS['success'] if self.time_left > 10 else COLORS['danger']
        pygame.draw.rect(surface, color, fill_rect, border_radius=10)

        # Buttons
        btn_font = pygame.font.Font(None, 36)
        for btn in self.buttons:
            pygame.draw.rect(surface, btn['color_val'], btn['rect'], border_radius=8)
            color_name = btn['color_name']
            text_color = COLORS['white'] if color_name != 'Yellow' else COLORS['bg_dark']
            text = btn_font.render(color_name, True, text_color)
            text_rect = text.get_rect(center=btn['rect'].center)
            surface.blit(text, text_rect)

        # Score
        score_font = pygame.font.Font(None, 48)
        score_text = score_font.render(f'Score: {self.score}', True, COLORS['white'])
        surface.blit(score_text, (20, 20))

        if self.game_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(200)
            overlay.fill((0, 0, 0))
            surface.blit(overlay, (0, 0))

            over_font = pygame.font.Font(None, 74)
            text = over_font.render('Time Up!', True, COLORS['danger'])
            text_rect = text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50))
            surface.blit(text, text_rect)

class GameTemplateManager:
    def __init__(self):
        self.templates = self.load_templates()

    def load_templates(self):
        # Simulated template library (in real app, fetch from server)
        return {
            "space_shooter": {
                "name": "Space Defender",
                "description": "Shoot asteroids, collect power-ups",
                "cost": 500,
                "id": "space_shooter"
            },
            "puzzle_blocks": {
                "name": "Block Puzzle",
                "description": "Fit blocks into the grid",
                "cost": 300,
                "id": "puzzle_blocks"
            },
            "racing": {
                "name": "Neon Racer",
                "description": "High-speed racing action",
                "cost": 750,
                "id": "racing"
            },
            "tower_defense": {
                "name": "Tower Defense",
                "description": "Defend your base from waves",
                "cost": 1000,
                "id": "tower_defense"
            }
        }

    def download_template(self, template_id):
        # Simulate download
        return self.templates.get(template_id)

class MainMenu:
    def __init__(self, screen, db):
        self.screen = screen
        self.db = db
        self.user = None
        self.current_game = None
        self.games = [
            SnakeGame(),
            MemoryGame(),
            ClickerGame(),
            ColorMatchGame()
        ]
        self.template_manager = GameTemplateManager()
        self.particles = ParticleSystem()
        self.state = "menu"  # menu, game, shop, tasks, templates
        self.selected_index = 0
        self.scroll_offset = 0
        self.font_large = pygame.font.Font(None, 74)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 36)
        self.load_user()

    def load_user(self):
        self.user = self.db.get_or_create_user("Player")
        # Unlock games based on user progress
        self.db.cursor.execute('SELECT game_id FROM unlocked_games WHERE user_id = ?', (self.user[0],))
        unlocked = self.db.cursor.fetchall()
        unlocked_ids = [u[0] for u in unlocked]

        for game in self.games:
            if game.game_id in unlocked_ids:
                game.cost = 0  # Mark as unlocked

    def handle_event(self, event):
        if self.state == "game" and self.current_game:
            self.current_game.handle_event(event)
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                if self.current_game.game_over:
                    coins, xp = self.current_game.get_rewards()
                    self.db.update_stats(self.user[1], coins=coins, xp=xp, games_played=1)
                    self.db.update_task_progress(self.user[0], 'play_games', 1)
                    self.db.update_task_progress(self.user[0], 'score_points', self.current_game.score)
                self.current_game = None
                self.state = "menu"
            return

        if event.type == pygame.KEYDOWN:
            if self.state == "menu":
                if event.key in (pygame.K_UP, pygame.K_w):
                    self.selected_index = max(0, self.selected_index - 1)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    self.selected_index = min(len(self.games) + 3, self.selected_index + 1)  # +3 for menu items
                elif event.key == pygame.K_RETURN:
                    self.select_menu_item()
                elif event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

            elif self.state == "templates":
                if event.key == pygame.K_ESCAPE:
                    self.state = "menu"
            elif self.state == "shop" or self.state == "tasks":
                if event.key == pygame.K_ESCAPE:
                    self.state = "menu"

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.state == "menu":
                self.check_menu_click(event.pos)
            elif self.state == "templates":
                self.check_template_click(event.pos)

    def select_menu_item(self):
        total_items = len(self.games) + 3  # games + shop + tasks + templates

        if self.selected_index < len(self.games):
            game = self.games[self.selected_index]
            if game.cost == 0:
                self.current_game = game
                self.current_game.reset()
                self.state = "game"
            else:
                if self.user[2] >= game.cost:  # Check coins
                    self.db.cursor.execute('UPDATE users SET coins = coins - ? WHERE id = ?',
                                         (game.cost, self.user[0]))
                    self.db.conn.commit()
                    self.db.unlock_game(self.user[0], game.game_id)
                    game.cost = 0
                    self.load_user()

        elif self.selected_index == len(self.games):
            self.state = "shop"
        elif self.selected_index == len(self.games) + 1:
            self.state = "tasks"
        elif self.selected_index == len(self.games) + 2:
            self.state = "templates"

    def check_menu_click(self, pos):
        menu_y_start = 250
        item_height = 80

        for i in range(len(self.games) + 3):
            rect = pygame.Rect(300, menu_y_start + i*item_height, 680, 70)
            if rect.collidepoint(pos):
                self.selected_index = i
                self.select_menu_item()
                break

    def check_template_click(self, pos):
        templates = list(self.template_manager.templates.values())
        y_start = 200

        for i, template in enumerate(templates):
            btn_rect = pygame.Rect(400, y_start + i*100, 480, 80)
            if btn_rect.collidepoint(pos):
                if self.user[2] >= template['cost']:
                    # Purchase template
                    self.db.cursor.execute('UPDATE users SET coins = coins - ? WHERE id = ?',
                                         (template['cost'], self.user[0]))
                    self.db.conn.commit()
                    # Add to unlocked games
                    self.games.append(BaseGame(template['name'], template['id'], 0))
                    del self.template_manager.templates[template['id']]
                    self.load_user()

    def update(self):
        self.particles.update_and_draw(self.screen)

        if self.state == "game" and self.current_game:
            self.current_game.update()

    def draw(self):
        # Background
        self.screen.fill(COLORS['bg_dark'])

        # Animated background particles
        if random.random() < 0.1:
            self.particles.spawn_burst(
                random.randint(0, SCREEN_WIDTH),
                random.randint(0, SCREEN_HEIGHT),
                random.choice([COLORS['primary'], COLORS['secondary'], COLORS['accent']]),
                3
            )

        if self.state == "menu":
            self.draw_menu()
        elif self.state == "game" and self.current_game:
            self.current_game.draw(self.screen)
            # Back hint
            hint = self.font_small.render("ESC to exit", True, COLORS['gray'])
            self.screen.blit(hint, (20, SCREEN_HEIGHT - 40))
        elif self.state == "templates":
            self.draw_templates()
        elif self.state == "tasks":
            self.draw_tasks()
        elif self.state == "shop":
            self.draw_shop()

        # Header with stats
        self.draw_header()

    def draw_header(self):
        header_rect = pygame.Rect(0, 0, SCREEN_WIDTH, 80)
        pygame.draw.rect(self.screen, COLORS['bg_light'], header_rect)

        # Coin display
        coin_text = self.font_medium.render(f"Coins: {self.user[2]}", True, COLORS['gold'])
        self.screen.blit(coin_text, (20, 20))

        # Level display
        level_text = self.font_medium.render(f'LVL {self.user[4]}', True, COLORS['primary'])
        self.screen.blit(level_text, (200, 20))

        # XP bar
        xp_rect = pygame.Rect(350, 25, 300, 30)
        pygame.draw.rect(self.screen, COLORS['bg_dark'], xp_rect, border_radius=15)
        xp_pct = (self.user[3] % 1000) / 1000
        fill_rect = pygame.Rect(350, 25, int(300 * xp_pct), 30)
        pygame.draw.rect(self.screen, COLORS['secondary'], fill_rect, border_radius=15)
        xp_text = self.font_small.render(f"{self.user[3]} XP", True, COLORS['white'])
        self.screen.blit(xp_text, (xp_rect.centerx - 30, xp_rect.centery - 10))

    def draw_menu(self):
        # Title
        shadow = self.font_large.render('ARCADE ZONE', True, COLORS['bg_light'])
        self.screen.blit(shadow, (SCREEN_WIDTH//2 - 195, 105))
        title = self.font_large.render('ARCADE ZONE', True, COLORS['primary'])
        self.screen.blit(title, (SCREEN_WIDTH//2 - 200, 100))

        subtitle = self.font_small.render('Select a game to play', True, COLORS['gray'])
        self.screen.blit(subtitle, (SCREEN_WIDTH//2 - 100, 180))

        # Game list
        menu_y = 250
        item_height = 80

        for i, game in enumerate(self.games):
            y_pos = menu_y + i * item_height
            is_selected = i == self.selected_index

            # Box
            box_color = COLORS['primary'] if is_selected else COLORS['bg_light']
            box_rect = pygame.Rect(300, y_pos, 680, 70)
            pygame.draw.rect(self.screen, box_color, box_rect, border_radius=12)

            if is_selected:
                pygame.draw.rect(self.screen, COLORS['white'], box_rect, width=3, border_radius=12)

            # Game title
            title_surf = self.font_medium.render(game.title, True, COLORS['white'])
            self.screen.blit(title_surf, (330, y_pos + 20))

            # Lock status
            if game.cost > 0:
                lock_text = self.font_small.render(f'[Locked] {game.cost} coins', True, COLORS['warning'])
                self.screen.blit(lock_text, (800, y_pos + 25))
            else:
                play_text = self.font_small.render('Play', True, COLORS['success'])
                self.screen.blit(play_text, (850, y_pos + 25))

        # Menu options
        menu_options = [
            ('Shop', len(self.games)),
            ('Daily Tasks', len(self.games) + 1),
            ('Download Games', len(self.games) + 2)
        ]

        for text, index in menu_options:
            y_pos = menu_y + index * item_height
            is_selected = index == self.selected_index

            box_color = COLORS['secondary'] if is_selected else COLORS['bg_light']
            box_rect = pygame.Rect(300, y_pos, 680, 70)
            pygame.draw.rect(self.screen, box_color, box_rect, border_radius=12)

            if is_selected:
                pygame.draw.rect(self.screen, COLORS['white'], box_rect, width=3, border_radius=12)

            text_surf = self.font_medium.render(text, True, COLORS['white'])
            self.screen.blit(text_surf, (330, y_pos + 20))

        # Instructions
        inst = self.font_small.render('Up/Down to navigate - ENTER to select', True, COLORS['gray'])
        self.screen.blit(inst, (SCREEN_WIDTH//2 - 150, 650))

    def draw_templates(self):
        title = self.font_large.render('Game Store', True, COLORS['primary'])
        self.screen.blit(title, (SCREEN_WIDTH//2 - 150, 100))

        templates = list(self.template_manager.templates.values())
        y_start = 200

        for i, template in enumerate(templates):
            btn_rect = pygame.Rect(400, y_start + i*100, 480, 80)
            pygame.draw.rect(self.screen, COLORS['bg_light'], btn_rect, border_radius=10)

            name = self.font_medium.render(template['name'], True, COLORS['white'])
            self.screen.blit(name, (420, y_start + i*100 + 10))

            desc = self.font_small.render(template['description'], True, COLORS['gray'])
            self.screen.blit(desc, (420, y_start + i*100 + 45))

            cost_color = COLORS['success'] if self.user[2] >= template['cost'] else COLORS['danger']
            cost_text = self.font_small.render(f"{template['cost']} coins", True, cost_color)
            self.screen.blit(cost_text, (800, y_start + i*100 + 30))

        back = self.font_small.render('Press ESC to go back', True, COLORS['gray'])
        self.screen.blit(back, (20, SCREEN_HEIGHT - 40))

    def draw_shop(self):
        title = self.font_large.render('Shop', True, COLORS['primary'])
        self.screen.blit(title, (SCREEN_WIDTH//2 - 60, 100))
        msg = self.font_medium.render('Coming soon – use Daily Tasks and Download Games for more!', True, COLORS['gray'])
        self.screen.blit(msg, (SCREEN_WIDTH//2 - 280, SCREEN_HEIGHT//2 - 20))
        back = self.font_small.render('Press ESC to go back', True, COLORS['gray'])
        self.screen.blit(back, (20, SCREEN_HEIGHT - 40))

    def draw_tasks(self):
        title = self.font_large.render('Daily Tasks', True, COLORS['primary'])
        self.screen.blit(title, (SCREEN_WIDTH//2 - 150, 100))

        tasks = self.db.get_daily_tasks(self.user[0])
        y_start = 200

        for i, task in enumerate(tasks):
            # task: (id, user_id, task_type, description, reward_coins, reward_xp, completed, progress, target, date_created?)
            completed = bool(task[6]) if len(task) > 6 else False
            progress = task[7] if len(task) > 7 else 0
            target = task[8] if len(task) > 8 else 0
            bg_color = COLORS['success'] if completed else COLORS['bg_light']
            rect = pygame.Rect(300, y_start + i*100, 680, 80)
            pygame.draw.rect(self.screen, bg_color, rect, border_radius=10)

            desc = self.font_medium.render(task[3], True, COLORS['white'])
            self.screen.blit(desc, (320, y_start + i*100 + 10))

            progress_str = f"{progress}/{target}"
            prog_text = self.font_small.render(f'Progress: {progress_str}', True, COLORS['gray'])
            self.screen.blit(prog_text, (320, y_start + i*100 + 45))

            reward_str = f'+{task[4]} coins +{task[5]} XP'
            reward_text = self.font_small.render(reward_str, True, COLORS['gold'])
            self.screen.blit(reward_text, (850, y_start + i*100 + 30))

        back = self.font_small.render('Press ESC to go back', True, COLORS['gray'])
        self.screen.blit(back, (20, SCREEN_HEIGHT - 40))

def main():
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Arcade Zone - Desktop Game Platform")
    clock = pygame.time.Clock()

    # Initialize database
    db = Database()

    # Create main menu
    menu = MainMenu(screen, db)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            menu.handle_event(event)

        menu.update()
        menu.draw()

        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()
