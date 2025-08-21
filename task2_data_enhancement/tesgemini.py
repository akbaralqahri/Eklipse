#!/usr/bin/env python3
"""
Test script to find the correct Gemini model name for your API key
"""

import os
import requests
import json

def test_gemini_models():
    """Test different Gemini model names to find the working one"""
    
    api_key = os.getenv('GOOGLE_AI_STUDIO_API_KEY')
    if not api_key:
        print("❌ No API key found! Set GOOGLE_AI_STUDIO_API_KEY environment variable")
        return
    
    print(f"🔑 Testing with API key: {api_key[:10]}...{api_key[-4:]}")
    
    # List of possible model names
    models_to_test = [
        "gemini-1.5-flash",
        "gemini-1.5-flash-latest", 
        "gemini-1.5-pro",
        "gemini-2.0-flash-exp",
        "gemini-pro",
        "models/gemini-1.5-flash",
        "models/gemini-pro"
        "gemini-2.5-flash",
    ]
    
    test_payload = {
        "contents": [{
            "parts": [{
                "text": "Say 'Working!' in one word"
            }]
        }],
        "generationConfig": {
            "maxOutputTokens": 10
        }
    }
    
    working_models = []
    
    for model in models_to_test:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        
        try:
            print(f"🧪 Testing model: {model}")
            response = requests.post(
                f"{url}?key={api_key}",
                headers={'Content-Type': 'application/json'},
                json=test_payload,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and len(result['candidates']) > 0:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    print(f"   ✅ SUCCESS! Response: {text.strip()}")
                    working_models.append(model)
                else:
                    print(f"   ⚠️  Response format issue: {result}")
            else:
                print(f"   ❌ Error {response.status_code}: {response.text[:100]}")
                
        except Exception as e:
            print(f"   ❌ Exception: {e}")
    
    print("\n" + "="*50)
    if working_models:
        print(f"✅ Working models found: {len(working_models)}")
        for model in working_models:
            print(f"   - {model}")
        print(f"\n💡 Use this model in your script: {working_models[0]}")
    else:
        print("❌ No working models found!")
        print("💡 Try checking your API key or visiting Google AI Studio to see available models")

def list_available_models():
    """List all available models from the API"""
    
    api_key = os.getenv('GOOGLE_AI_STUDIO_API_KEY')
    if not api_key:
        return
    
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if 'models' in data:
                print(f"\n📋 Available models from API:")
                for model in data['models']:
                    name = model.get('name', 'Unknown')
                    print(f"   - {name}")
            else:
                print("No models found in response")
        else:
            print(f"Failed to list models: {response.status_code}")
            
    except Exception as e:
        print(f"Error listing models: {e}")

if __name__ == "__main__":
    print("🔍 Testing Gemini Models for Your API Key")
    print("="*50)
    
    test_gemini_models()
    list_available_models()
    
    print("\n🎯 Next steps:")
    print("1. Use the working model name in your script")
    print("2. Update the base_url in GameDataEnhancer class")
    print("3. Run the enhanced game_enhancement.py script")