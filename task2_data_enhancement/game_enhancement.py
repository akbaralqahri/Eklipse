#!/usr/bin/env python3
"""
Eklipse AI Data Optimization Test - Task 2
Game Data Enhancement with Google AI Studio API (Gemini 2.5 Flash)

FIXED VERSION: Reads .env file properly

Author: Data Analyst Candidate
Date: 2025
"""

import pandas as pd
import os
import time
import logging
import requests
import json
from typing import Optional, Dict, Any
import sys

# FIXED: Add dotenv import for reading .env file
try:
    from dotenv import load_dotenv
    DOTENV_AVAILABLE = True
except ImportError:
    DOTENV_AVAILABLE = False
    print("⚠️  python-dotenv not installed. Install with: pip install python-dotenv")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('game_enhancement.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class GameDataEnhancer:
    """
    A class to enhance game data using Google AI Studio API (Gemini 2.5 Flash)
    """
    
    def __init__(self, api_key: str):
        """
        Initialize the GameDataEnhancer with API key
        
        Args:
            api_key (str): Google AI Studio API key
        """
        self.api_key = api_key
        # Use Gemini 1.5 Flash (most commonly available)
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
        self.rate_limit_delay = 2
        
    def _make_api_request(self, prompt: str, max_retries: int = 3) -> Optional[str]:
        """
        Make a request to Google AI Studio API with error handling
        """
        headers = {
            'Content-Type': 'application/json',
        }
        
        payload = {
            "contents": [{
                "parts": [{
                    "text": prompt
                }]
            }],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 50,
                "topP": 0.8,
                "topK": 10
            }
        }
        
        for attempt in range(max_retries):
            try:
                response = requests.post(
                    f"{self.base_url}?key={self.api_key}",
                    headers=headers,
                    json=payload,
                    timeout=30
                )
                
                if response.status_code == 200:
                    result = response.json()
                    if 'candidates' in result and len(result['candidates']) > 0:
                        text = result['candidates'][0]['content']['parts'][0]['text']
                        return text.strip()
                    else:
                        logger.warning(f"No candidates in response: {result}")
                        
                elif response.status_code == 429:
                    wait_time = (attempt + 1) * 10
                    logger.warning(f"Rate limit exceeded, waiting {wait_time} seconds...")
                    time.sleep(wait_time)
                    continue
                    
                elif response.status_code == 404:
                    logger.error("Model not found! Trying alternative models...")
                    # Try alternative model names
                    alt_models = [
                        "gemini-1.5-flash-latest",
                        "gemini-1.5-pro", 
                        "gemini-2.0-flash-exp"
                    ]
                    for model in alt_models:
                        alt_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
                        try:
                            alt_response = requests.post(
                                f"{alt_url}?key={self.api_key}",
                                headers=headers,
                                json=payload,
                                timeout=30
                            )
                            if alt_response.status_code == 200:
                                logger.info(f"Success with model: {model}")
                                self.base_url = alt_url
                                result = alt_response.json()
                                if 'candidates' in result and len(result['candidates']) > 0:
                                    return result['candidates'][0]['content']['parts'][0]['text'].strip()
                        except:
                            continue
                    
                else:
                    logger.error(f"API request failed with status {response.status_code}: {response.text}")
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"Request exception on attempt {attempt + 1}: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    
        return None
    
    def get_game_genre(self, game_title: str) -> str:
        """Get game genre using AI API"""
        prompt = f"""Game: {game_title}

Choose ONE genre: Action, Adventure, RPG, Strategy, Sports, Racing, Simulation, Puzzle, Fighting, Shooter, Horror, Platformer, MOBA, MMO, Survival, Indie

Answer with only the genre word:"""
        
        result = self._make_api_request(prompt)
        if result:
            genre = result.strip().replace('"', '').replace("'", "").split()[0]
            valid_genres = [
                "Action", "Adventure", "RPG", "Strategy", "Sports", "Racing", 
                "Simulation", "Puzzle", "Fighting", "Shooter", "Horror", 
                "Platformer", "MOBA", "MMO", "Survival", "Indie"
            ]
            for valid_genre in valid_genres:
                if valid_genre.lower() in genre.lower():
                    return valid_genre
            return "Action"
        return "Unknown"
    
    def get_game_description(self, game_title: str) -> str:
        """Get short game description using AI API"""
        prompt = f"""Game: {game_title}

Write a 20-word description focusing on gameplay:"""
        
        result = self._make_api_request(prompt)
        if result:
            description = result.strip().replace('"', '').replace("'", "")
            words = description.split()
            if len(words) > 25:
                description = " ".join(words[:25])
            return description
        return "Exciting video game experience"
    
    def get_player_mode(self, game_title: str) -> str:
        """Get player mode using AI API"""
        prompt = f"""Game: {game_title}

Player mode options: Singleplayer, Multiplayer, Both

Answer with only one word:"""
        
        result = self._make_api_request(prompt)
        if result:
            mode = result.strip().replace('"', '').replace("'", "").split()[0]
            valid_modes = ["Singleplayer", "Multiplayer", "Both"]
            for valid_mode in valid_modes:
                if valid_mode.lower() in mode.lower():
                    return valid_mode
            return "Both"
        return "Unknown"
    
    def enhance_dataset(self, input_file: str, output_file: str) -> bool:
        """Enhance the complete dataset"""
        try:
            logger.info(f"Loading dataset from {input_file}")
            df = pd.read_csv(input_file)
            logger.info(f"Loaded {len(df)} games")
            
            # Initialize new columns
            df['genre'] = ''
            df['short_description'] = ''
            df['player_mode'] = ''
            
            # Process each game
            for idx, row in df.iterrows():
                game_title = row['game_title']
                logger.info(f"Processing game {idx + 1}/{len(df)}: {game_title}")
                
                # Get genre
                try:
                    genre = self.get_game_genre(game_title)
                    df.at[idx, 'genre'] = genre
                    logger.info(f"  Genre: {genre}")
                    time.sleep(self.rate_limit_delay)
                except Exception as e:
                    logger.error(f"  Error getting genre: {e}")
                    df.at[idx, 'genre'] = "Unknown"
                
                # Get description
                try:
                    description = self.get_game_description(game_title)
                    df.at[idx, 'short_description'] = description
                    logger.info(f"  Description: {description[:50]}...")
                    time.sleep(self.rate_limit_delay)
                except Exception as e:
                    logger.error(f"  Error getting description: {e}")
                    df.at[idx, 'short_description'] = "Exciting gaming experience"
                
                # Get player mode
                try:
                    player_mode = self.get_player_mode(game_title)
                    df.at[idx, 'player_mode'] = player_mode
                    logger.info(f"  Player Mode: {player_mode}")
                    time.sleep(self.rate_limit_delay)
                except Exception as e:
                    logger.error(f"  Error getting player mode: {e}")
                    df.at[idx, 'player_mode'] = "Unknown"
                
                # Save progress every 5 games
                if (idx + 1) % 5 == 0:
                    logger.info(f"Saving progress... ({idx + 1}/{len(df)} completed)")
                    df.to_csv(f"{output_file}.tmp", index=False)
            
            # Save final result
            df.to_csv(output_file, index=False)
            logger.info(f"Enhancement complete! Saved to {output_file}")
            
            # Clean up temporary file
            if os.path.exists(f"{output_file}.tmp"):
                os.remove(f"{output_file}.tmp")
                
            return True
            
        except Exception as e:
            logger.error(f"Error enhancing dataset: {e}")
            return False

def get_api_key():
    """
    FIXED: Get API key from multiple sources (.env file, environment variable, or manual input)
    """
    # Try to load .env file first
    if DOTENV_AVAILABLE:
        load_dotenv()
        print("📁 Loaded .env file")
    
    # Check for API key in environment variables
    api_key = os.getenv('GOOGLE_AI_STUDIO_API_KEY')
    
    if api_key:
        print(f"✅ API key found: {api_key[:10]}...{api_key[-4:]}")
        return api_key
    
    # If no API key found, check if .env file exists
    if os.path.exists('.env'):
        print("📄 Found .env file, but no GOOGLE_AI_STUDIO_API_KEY found in it")
        with open('.env', 'r') as f:
            content = f.read()
            print("📋 Contents of .env file:")
            print(content[:200] + "..." if len(content) > 200 else content)
    else:
        print("❌ No .env file found in current directory")
    
    # Manual input as fallback
    print("\n💡 Options to fix this:")
    print("1. Create/fix .env file with: GOOGLE_AI_STUDIO_API_KEY=your_api_key")
    print("2. Set environment variable: export GOOGLE_AI_STUDIO_API_KEY='your_api_key'")
    print("3. Enter API key manually now")
    
    manual_key = input("\n🔑 Enter your API key manually (or press Enter to exit): ").strip()
    if manual_key:
        return manual_key
    
    return None

def main():
    """
    FIXED: Main function with better API key handling
    """
    print("🚀 Starting Eklipse Game Data Enhancement")
    print("=" * 50)
    
    # Get API key from multiple sources
    api_key = get_api_key()
    
    if not api_key:
        print("❌ No API key provided. Exiting...")
        sys.exit(1)
    
    # File paths
    input_file = "Game Thumbnail.csv"
    output_file = "enhanced_games.csv"
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"❌ Error: Input file '{input_file}' not found")
        print("📁 Files in current directory:")
        for file in os.listdir('.'):
            if file.endswith('.csv'):
                print(f"   - {file}")
        sys.exit(1)
    
    # Initialize enhancer
    enhancer = GameDataEnhancer(api_key)
    
    # Run enhancement
    print(f"\n🎯 Starting enhancement process...")
    print(f"📥 Input file: {input_file}")
    print(f"📤 Output file: {output_file}")
    print("⏳ This may take several minutes due to API rate limits...")
    
    success = enhancer.enhance_dataset(input_file, output_file)
    
    if success:
        print(f"\n✅ Enhancement completed successfully!")
        print(f"💾 Enhanced dataset saved to: {output_file}")
        
        # Display summary
        try:
            df = pd.read_csv(output_file)
            print(f"\n📊 Dataset Summary:")
            print(f"Total games: {len(df)}")
            print(f"\n🎮 Genres distribution:")
            print(df['genre'].value_counts().head())
            print(f"\n👥 Player modes distribution:")
            print(df['player_mode'].value_counts())
        except Exception as e:
            print(f"⚠️  Could not read output file for summary: {e}")
        
    else:
        print("❌ Enhancement failed. Check the log file for details.")
        sys.exit(1)

if __name__ == "__main__":
    main()