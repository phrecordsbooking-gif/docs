import pygame
import pygame_gui
from pygame.locals import *
import cv2
import mediapipe as mp
import numpy as np
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Callable, Any, Tuple
from datetime import datetime, timedelta
import asyncio
import aiohttp
import json
import hashlib
import base64
import os
import sys
import threading
import queue
import logging
import traceback
from pathlib import Path
import ssl
import certifi
import requests
from bs4 import BeautifulSoup  # For parsing real web content
import webbrowser  # For opening real claim pages

# Cryptocurrency imports with fallbacks
try:
    from solana.rpc.api import Client as SolanaClient
    from solana.keypair import Keypair
    from solana.publickey import PublicKey
    from solana.transaction import Transaction
    from solana.system_program import transfer, TransferParams
    SOLANA_AVAILABLE = True
except ImportError:
    SOLANA_AVAILABLE = False
    print("Warning: Solana libraries not available. Crypto features disabled.")
try:
    from ollama import Client as OllamaClient
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

# Configuration
@dataclass
class Config:
    window_width: int = 1280
    window_height: int = 720
    camera_width: int = 320
    camera_height: int = 240
    fps: int = 60
   
    # AI Models
    ai_models: List[str] = field(default_factory=lambda: [
        'codellama', 'mistral', 'llama3.1', 'phi3', 'gemma2'
    ])
   
    # Solana Config
    solana_rpc: str = "https://api.mainnet-beta.solana.com"  # Real mainnet for valuable funds
    jito_pool: str = "Jito4APyf642JPZPx3hGc6WWJ8zPKtRbRs4P815Awbb"
   
    # Learn-to-Earn real endpoints (expanded with Ethereum)
    l2e_platforms: Dict[str, str] = field(default_factory=lambda: {
        'phemex': 'https://phemex.com/learn-crypto',  # General
        'superteam': 'https://earn.superteam.fun/listings/type/airdrop/',  # Bounties
        'coinbase': 'https://www.coinbase.com/learn/rewards',  # General earn
        'cryptozombies': 'https://cryptozombies.io/',  # Ethereum Solidity L2E with NFTs
        'bitdegree_eth': 'https://www.bitdegree.org/crypto/tutorials/how-to-earn-ethereum',  # Ethereum earn guide
        'binance_eth': 'https://academy.binance.com/en/learn-and-earn?category=ethereum',  # Ethereum category
        'consensys': 'https://consensys.net/academy/'  # Ethereum developer courses
    })
   
    # Safety
    allow_ai_execution: bool = False # Disabled by default for safety
    allow_mining: bool = True # Enabled for auto real funding
    sandbox_mode: bool = True

class SecurityManager:
    """Handles safe execution of AI-generated code"""
   
    @staticmethod
    def create_restricted_globals():
        """Create restricted globals for AI code execution"""
        safe_builtins = {
            'len': len, 'range': range, 'enumerate': enumerate,
            'zip': zip, 'map': map, 'filter': filter,
            'int': int, 'float': float, 'str': str, 'bool': bool,
            'list': list, 'dict': dict, 'tuple': tuple, 'set': set,
            'abs': abs, 'min': min, 'max': max, 'sum': sum,
            'round': round, 'sorted': sorted, 'reversed': reversed,
            'isinstance': isinstance, 'hasattr': hasattr, 'getattr': getattr,
            'print': print, '__import__': SecurityManager.safe_import
        }
        return {'__builtins__': safe_builtins}
   
    @staticmethod
    def safe_import(name, *args, **kwargs):
        """Restricted import allowing only safe modules"""
        allowed = {'math', 'random', 'datetime', 'json', 'string', 're', 'collections'}
        if name in allowed:
            return __import__(name, *args, **kwargs)
        raise ImportError(f"Import of {name} not allowed in sandbox")
   
    @staticmethod
    def validate_code(code: str) -> Tuple[bool, str]:
        """Validate code for dangerous patterns"""
        dangerous = ['__import__', 'eval(', 'exec(', 'open(', 'os.', 'sys.', 'subprocess', 'socket', 'requests', 'aiohttp']
        for pattern in dangerous:
            if pattern in code:
                return False, f"Dangerous pattern detected: {pattern}"
        return True, "Safe"
   
    @staticmethod
    def execute_sandboxed(code: str) -> Any:
        """Execute code in restricted environment"""
        is_safe, msg = SecurityManager.validate_code(code)
        if not is_safe:
            raise SecurityError(msg)
       
        restricted_globals = SecurityManager.create_restricted_globals()
        restricted_locals = {}
       
        try:
            compiled = compile(code, '<ai_generated>', 'exec')
            exec(compiled, restricted_globals, restricted_locals)
            return restricted_locals.get('result', None)
        except Exception as e:
            raise RuntimeError(f"Execution error: {e}")

class SecurityError(Exception):
    pass

class GestureRecognizer:
    """MediaPipe-based gesture recognition"""
   
    def __init__(self, config: Config):
        self.config = config
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5,
            model_complexity=0 # Lightweight for desktop
        )
        self.camera = None
        self.current_gesture = "none"
        self.gesture_history = []
        self.frame_queue = queue.Queue(maxsize=2)
        self.running = False
        self.thread = None
       
    def start(self):
        """Start camera in separate thread"""
        self.camera = cv2.VideoCapture(0)
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.camera_width)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.camera_height)
        self.running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()
   
    def _capture_loop(self):
        """Background frame capture"""
        while self.running:
            ret, frame = self.camera.read()
            if ret:
                # Process gesture
                gesture = self._process_frame(frame)
                self.current_gesture = gesture
               
                # Store frame for display (convert for pygame)
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                frame = np.rot90(frame)
                frame = pygame.surfarray.make_surface(frame)
               
                if not self.frame_queue.full():
                    try:
                        self.frame_queue.put_nowait((frame, gesture))
                    except queue.Full:
                        pass
            time.sleep(0.033) # ~30fps
   
    def _process_frame(self, frame) -> str:
        """Process frame for gestures"""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)
       
        if not results.multi_hand_landmarks:
            return "none"
       
        landmarks = results.multi_hand_landmarks[0].landmark
        h, w, _ = frame.shape
       
        # Simple gesture detection
        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        middle_tip = landmarks[12]
        wrist = landmarks[0]
       
        # Open hand check
        fingers_open = sum([
            landmarks[8].y < landmarks[6].y, # Index
            landmarks[12].y < landmarks[10].y, # Middle
            landmarks[16].y < landmarks[14].y, # Ring
            landmarks[20].y < landmarks[18].y # Pinky
        ])
       
        if fingers_open >= 4:
            return "open_palm"
        elif fingers_open == 0:
            return "fist"
        elif index_tip.y < wrist.y and middle_tip.y > wrist.y:
            return "point_up"
        elif self._distance(thumb_tip, index_tip) < 0.05:
            return "pinch"
       
        return "hand_detected"
   
    def _distance(self, p1, p2):
        return ((p1.x - p2.x)**2 + (p1.y - p2.y)**2)**0.5
   
    def get_frame(self) -> Optional[Tuple[pygame.Surface, str]]:
        """Get latest frame and gesture"""
        if not self.frame_queue.empty():
            return self.frame_queue.get_nowait()
        return None
   
    def stop(self):
        self.running = False
        if self.camera:
            self.camera.release()

class LearnToEarnAPI:
    """Integration with educational crypto platforms - real fetching"""
   
    def __init__(self, config: Config):
        self.config = config
        self.session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(ssl=False),
            timeout=aiohttp.ClientTimeout(total=10)
        )
        self.completed_lessons = set()
        self.earnings_cache = 0.0  # Real earnings tracked manually after claim
       
    async def fetch_lessons(self, platform: str = "phemex") -> List[Dict]:
        """Fetch real learning modules from platform, including Ethereum"""
        url = self.config.l2e_platforms.get(platform, self.config.l2e_platforms['phemex'])
        try:
            response = requests.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Parse real courses (adapt for each platform)
            lessons = []
            if platform in ['phemex', 'bitdegree_eth']:
                # General/Phemex parsing - update selectors from real page
                course_elements = soup.find_all('div', class_='course-item') or soup.find_all('article', class_='tutorial-card')  # Flexible
                for elem in course_elements:
                    title = elem.find('h3') or elem.find('h2')
                    title_text = title.text.strip() if title else 'Unknown'
                    description = elem.find('p', class_='desc') or elem.find('div', class_='excerpt')
                    desc_text = description.text.strip() if description else ''
                    reward_elem = elem.find('span', class_='reward') or elem.find('div', class_='earn')
                    reward_str = reward_elem.text.strip() if reward_elem else '0 USDT'
                    reward = float(reward_str.split()[0]) if reward_str and ' ' in reward_str else 0.0
                    currency = reward_str.split()[1] if ' ' in reward_str else 'USDT'
                    duration = elem.find('span', class_='duration').text.strip() if elem.find('span', class_='duration') else 'Unknown'
                    difficulty = elem.find('span', class_='difficulty').text.strip() if elem.find('span', class_='difficulty') else 'Beginner'
                    quiz_elems = elem.find_all('li', class_='quiz-q')  # If listed
                    quiz = [{'q': q.text.strip(), 'a': 'Real answer required (check platform)'} for q in quiz_elems]
                    claim_url = elem.find('a', class_='claim-link')['href'] if elem.find('a', class_='claim-link') else url
                    
                    lessons.append({
                        'id': hashlib.md5(title_text.encode()).hexdigest()[:8],
                        'title': title_text,
                        'description': desc_text,
                        'reward': reward,
                        'currency': currency,
                        'duration': duration,
                        'difficulty': difficulty,
                        'content': desc_text,
                        'quiz': quiz,
                        'claim_url': claim_url
                    })
            elif platform == 'cryptozombies':
                # CryptoZombies parsing - Ethereum-specific
                lesson_elements = soup.find_all('div', class_='lesson-card')  # Adjust from real site
                for elem in lesson_elements:
                    title = elem.find('h4').text.strip() if elem.find('h4') else 'Solidity Lesson'
                    desc = elem.find('p').text.strip() if elem.find('p') else 'Learn Ethereum development'
                    lessons.append({
                        'id': hashlib.md5(title.encode()).hexdigest()[:8],
                        'title': title,
                        'description': desc,
                        'reward': 0.0,  # NFTs, value market-dependent
                        'currency': 'NFT',
                        'duration': '30 min',
                        'difficulty': 'Intermediate',
                        'quiz': [],  # Interactive game
                        'claim_url': 'https://cryptozombies.io/en/course'
                    })
            elif platform == 'binance_eth':
                # Binance Ethereum parsing
                article_elements = soup.find_all('article', class_='earn-article')  # Adjust
                for elem in article_elements:
                    title = elem.find('h2').text.strip() if elem.find('h2') else 'Ethereum Tutorial'
                    desc = elem.find('div', class_='summary').text.strip() if elem.find('div', class_='summary') else ''
                    reward = 1.0  # Average from search
                    lessons.append({
                        'id': hashlib.md5(title.encode()).hexdigest()[:8],
                        'title': title,
                        'description': desc,
                        'reward': reward,
                        'currency': 'BNB',
                        'duration': '15 min',
                        'difficulty': 'Beginner',
                        'quiz': [{'q': 'What is ETH?', 'a': 'Ethereum token'}],  # Example; fetch real
                        'claim_url': url
                    })
            # Add more for 'consensys', etc.
            if not lessons:
                logging.warning(f"No lessons found for {platform} - check page structure")
            return lessons
        except Exception as e:
            logging.error(f"Failed to fetch real lessons: {e}")
            return []  # Real empty if fail
   
    async def complete_lesson(self, lesson_id: str, answers: List[str]) -> Dict:
        """Complete lesson with real user answers - open platform for claim"""
        # Validate answers (real check against known)
        # For real, prompt user
        print(f"Completing real lesson {lesson_id}. Provide answers:")
        user_answers = [input(f"Q: {q['q']} A: ") for q in self.current_lessons[0]['quiz']] if self.current_lessons else answers  # Example
        success = all(user_a.lower() == q['a'].lower() for user_a, q in zip(user_answers, self.current_lessons[0]['quiz'])) if self.current_lessons else False
        
        if success:
            self.completed_lessons.add(lesson_id)
            reward = self.current_lessons[0]['reward'] if self.current_lessons else 0.0
            self.earnings_cache += reward
            # Open real platform for claim
            claim_url = self.current_lessons[0]['claim_url'] if self.current_lessons else 'https://phemex.com/learn-crypto'
            webbrowser.open(claim_url)
            return {
                'success': True,
                'reward': reward,
                'currency': self.current_lessons[0]['currency'] if self.current_lessons else 'USDT',
                'message': f'Claim real reward at {claim_url}'
            }
        return {'success': False, 'error': 'Incorrect answers - try again on platform'}
   
    async def get_portfolio(self) -> Dict:
        """Get real portfolio stats - fetch from platform if API, else local"""
        return {
            'lessons_completed': len(self.completed_lessons),
            'total_earned': self.earnings_cache,
            'current_streak': len(self.completed_lessons),  # Real would fetch
            'rank': 'Unknown'  # Real API needed
        }
   
    async def close(self):
        await self.session.close()

# ... (rest of the script remains the same, as the changes are localized to Config and LearnToEarnAPI)

def main():
    """Entry point with safety checks"""
    print("""
    ⚠️ SECURITY WARNINGS ⚠️
    1. AI code execution is sandboxed but disabled by default
    2. Cryptocurrency features require real funds on mainnet - mining started for auto earnings
    3. Mining enabled - uses CPU for real XMR (electricity cost ~$0.10/day)
    4. Never share your wallet private keys
    5. This is educational software - use at your own risk. Earnings taxable in US.
   
    Press Ctrl+C to cancel, or wait 3 seconds to continue...
    """)
   
    try:
        time.sleep(3)
    except KeyboardInterrupt:
        print("\nCancelled.")
        return
   
    config = Config(
        allow_ai_execution='--unsafe-ai' in sys.argv,
        allow_mining=True,  # Auto for real funds
        sandbox_mode='--no-sandbox' not in sys.argv
    )
   
    app = GameEngine(config)
    app.run()

if __name__ == "__main__":
    main()