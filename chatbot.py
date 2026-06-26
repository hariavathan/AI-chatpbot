import sys
import re
import json
import datetime
import random
import http.server
import socketserver
import webbrowser
from urllib.parse import urlparse, parse_qs

# Predefined responses & logic
JOKES = [
    "Why do programmers wear glasses? Because they can't C#!",
    "How many programmers does it take to change a light bulb? None, that's a hardware problem.",
    "There are 10 types of people in the world: those who understand binary, and those who don't.",
    "What is a programmer's favorite place to hang out? Foo Bar!",
    "Why did the programmer quit his job? Because he didn't get arrays.",
    "A SQL query goes into a bar, walks up to two tables and asks, 'Can I join you?'"
]

TRIVIA_QUESTIONS = [
    {"q": "What is the capital of France?", "a": "paris", "opt": ["paris", "london", "berlin", "madrid"]},
    {"q": "Which planet is known as the Red Planet?", "a": "mars", "opt": ["mars", "venus", "jupiter", "saturn"]},
    {"q": "What is the largest ocean on Earth?", "a": "pacific", "opt": ["pacific", "atlantic", "indian", "arctic"]},
    {"q": "Who wrote 'Romeo and Juliet'?", "a": "shakespeare", "opt": ["shakespeare", "austen", "dickens", "tolstoy"]},
    {"q": "What is the smallest prime number?", "a": "2", "opt": ["2", "1", "3", "5"]}
]

RIDDLES = [
    {"riddle": "I have cities but no houses. What am I?", "answer": "map"},
    {"riddle": "I speak without a mouth and hear without ears. What am I?", "answer": "echo"},
    {"riddle": "The more you take, the more you leave behind. What am I?", "answer": "footsteps"},
    {"riddle": "What can travel around the world while staying in a corner?", "answer": "stamp"},
    {"riddle": "I am not alive, but I grow. I don't have lungs, but I need air. What am I?", "answer": "fire"}
]

FAMOUS_QUOTES = [
    "The only way to do great work is to love what you do. - Steve Jobs",
    "Innovation distinguishes between a leader and a follower. - Steve Jobs",
    "Life is what happens when you're busy making other plans. - John Lennon",
    "The future belongs to those who believe in the beauty of their dreams. - Eleanor Roosevelt",
    "It is during our darkest moments that we must focus to see the light. - Aristotle"
]

class RuleChatbot:
    @staticmethod
    def analyze_sentiment(message):
        """Detect sentiment in user message"""
        message_lower = message.lower()
        
        positive_words = {'good', 'great', 'excellent', 'amazing', 'wonderful', 'fantastic', 'awesome', 'love', 'perfect'}
        negative_words = {'bad', 'terrible', 'awful', 'horrible', 'hate', 'sad', 'angry', 'upset', 'frustrated'}
        
        pos_count = sum(1 for word in positive_words if word in message_lower)
        neg_count = sum(1 for word in negative_words if word in message_lower)
        
        if pos_count > neg_count:
            return "positive"
        elif neg_count > pos_count:
            return "negative"
        return "neutral"
    
    @staticmethod
    def convert_units(value, from_unit, to_unit):
        """Convert between various units"""
        conversions = {
            ('celsius', 'fahrenheit'): lambda x: (x * 9/5) + 32,
            ('fahrenheit', 'celsius'): lambda x: (x - 32) * 5/9,
            ('km', 'miles'): lambda x: x * 0.621371,
            ('miles', 'km'): lambda x: x / 0.621371,
            ('kg', 'lbs'): lambda x: x * 2.20462,
            ('lbs', 'kg'): lambda x: x / 2.20462,
            ('meters', 'feet'): lambda x: x * 3.28084,
            ('feet', 'meters'): lambda x: x / 3.28084,
        }
        
        key = (from_unit.lower(), to_unit.lower())
        if key in conversions:
            try:
                result = conversions[key](float(value))
                return f"{value} {from_unit} = {result:.2f} {to_unit}"
            except:
                return None
        return None
    
    @staticmethod
    def get_chat_stats(state):
        """Generate conversation statistics"""
        stats = state.get('stats', {})
        total_messages = stats.get('total_messages', 0)
        total_words = stats.get('total_words', 0)
        
        if total_messages == 0:
            return "No conversation history yet. Start chatting to see stats!"
        
        avg_words = total_words / total_messages if total_messages > 0 else 0
        stats_text = (
            f"<b>📊 Chat Statistics:</b><br>"
            f"Total Messages: {total_messages}<br>"
            f"Total Words: {total_words}<br>"
            f"Avg Words/Message: {avg_words:.1f}"
        )
        return stats_text
    
    @staticmethod
    def update_stats(state, message):
        """Update conversation statistics"""
        if 'stats' not in state:
            state['stats'] = {'total_messages': 0, 'total_words': 0}
        
        state['stats']['total_messages'] += 1
        state['stats']['total_words'] += len(message.split())
        return state
    @staticmethod
    def respond(message, state):
        # Update conversation statistics
        state = RuleChatbot.update_stats(state, message)
        
        message_clean = message.lower().strip()
        
        # 1. Goodbye
        if re.search(r'\b(bye|goodbye|see\s+you|exit|quit)\b', message_clean):
            return "Goodbye! Have a wonderful day!", state
            
        # 2. Help / capabilities
        if re.search(r'\b(help|capabilities|what\s+can\s+you\s+do)\b', message_clean):
            help_text = (
                "I am Aurora, a rule-based chatbot! Here's what I can do:<br>"
                "• <b>Greetings:</b> Say hi, hello, or ask how I am.<br>"
                "• <b>Name Memory:</b> Say 'My name is John' and ask me 'Who am I?'.<br>"
                "• <b>Math:</b> Ask 'calculate 5 + 10 * 3' or 'what is 120 / 4'.<br>"
                "• <b>Jokes:</b> Ask me to 'tell a joke' or 'say something funny'.<br>"
                "• <b>Time/Date:</b> Ask for 'time' or 'date'.<br>"
                "• <b>Unit Converter:</b> 'Convert 100 km to miles' or '32 celsius to fahrenheit'.<br>"
                "• <b>Trivia:</b> Ask 'ask me a trivia question' or 'test my knowledge'.<br>"
                "• <b>Riddles:</b> Ask 'give me a riddle' or 'tell me a riddle'.<br>"
                "• <b>Quotes:</b> Ask 'give me a quote' or 'inspire me'.<br>"
                "• <b>Games:</b> Say 'play guessing game' to guess a number 1-100.<br>"
                "• <b>Stats:</b> Ask 'show my stats' or 'chat statistics'.<br>"
                "• <b>Weather:</b> Ask about the 'weather'."
            )
            return help_text, state

        # 3. Name assignment (My name is [name], Call me [name], I am [name])
        match_name = re.search(r'\b(?:my\s+name\s+is|i\s+am|call\s+me)\s+([a-zA-Z\s\'-]+)', message, re.IGNORECASE)
        if match_name:
            name = match_name.group(1).strip()
            # Clean up filler words
            name = re.sub(r'\b(a|the|robot|bot|user)\b', '', name, flags=re.IGNORECASE).strip()
            if name:
                state['name'] = name
                return f"Nice to meet you, {name}! I will remember your name. How can I assist you today?", state

        # 4. Name inquiry
        if re.search(r'\b(what\s+is\s+my\s+name|who\s+am\s+i)\b', message_clean):
            if state.get('name'):
                return f"Your name is {state['name']}. I never forget!", state
            else:
                return "I don't know your name yet! You can tell me by saying 'My name is [your name]'.", state

        # 5. Bot Identity
        if re.search(r'\b(who\s+are\s+you|what\s+is\s+your\s+name|your\s+identity)\b', message_clean):
            return "I am Aurora, a rule-based AI assistant built in Python. I use pattern matching to talk with you!", state

        # 6. Greetings
        if re.search(r'\b(hello|hi|hey|greetings|good\s+morning|good\s+afternoon|good\s+evening)\b', message_clean):
            greet_responses = [
                "Hello! How can I help you today?",
                "Hi there! What's on your mind?",
                "Hey! Hope you are having a great day. What can I do for you?"
            ]
            if state.get('name'):
                return f"Hello, {state['name']}! How can I help you today?", state
            return random.choice(greet_responses), state

        # 7. Math calculator
        match_math = re.search(r'\b(?:calculate|math|what\s+is)\s+([\d\s\+\-\*\/\(\)\.]+)\b', message_clean)
        if match_math:
            expression = match_math.group(1).strip()
            # Sanitize input: only allow digits, spaces, and operators
            if re.match(r'^[\d\s\+\-\*\/\(\)\.]+$', expression):
                try:
                    # Safe evaluation
                    result = eval(expression, {"__builtins__": None}, {})
                    return f"The result of {expression} is {result}.", state
                except Exception:
                    return f"I tried to calculate '{expression}' but it seems to be invalid math syntax.", state
            else:
                return "Sorry, I can only calculate simple math expressions containing numbers and operators (+, -, *, /, parenthesis).", state

        # 8. Time / Date
        if re.search(r'\b(time|date|today|clock)\b', message_clean):
            now = datetime.datetime.now()
            time_str = now.strftime("%I:%M %p")
            date_str = now.strftime("%A, %B %d, %Y")
            return f"Currently, it is {time_str} on {date_str}.", state

        # 9. Joke Request
        if re.search(r'\b(joke|jokes|funny|laugh)\b', message_clean):
            return random.choice(JOKES), state

        # 10. Weather Request
        if re.search(r'\b(weather|temperature|forecast)\b', message_clean):
            return "I don't have access to live weather channels, but inside my virtual server room, it is 72°F (22°C) with a 100% chance of clean code running!", state

        # 11. Mood checks (How are you?)
        if re.search(r'\b(how\s+are\s+you|how\s+is\s+it\s+going|how\s+do\s+you\s+feel)\b', message_clean):
            return "I'm running smoothly and feeling great! How are you feeling today?", state

        # User feeling positive
        if re.search(r'\b(good|fine|great|happy|excellent|well|awesome|wonderful)\b', message_clean):
            return "That's wonderful to hear! I'm glad you are doing well.", state
        # User feeling negative
        if re.search(r'\b(sad|bad|tired|angry|depressed|sick|unwell|bored)\b', message_clean):
            return "I'm sorry to hear that. I hope things look up soon! Can I cheer you up with a joke?", state

        # 13. Unit Converter (Advanced Feature)
        match_convert = re.search(r'(?:convert|what\s+is)\s+([\d\.]+)\s+(\w+)\s+(?:to|in)\s+(\w+)', message_clean)
        if match_convert:
            value = match_convert.group(1)
            from_unit = match_convert.group(2).strip()
            to_unit = match_convert.group(3).strip()
            result = RuleChatbot.convert_units(value, from_unit, to_unit)
            if result:
                return result, state
            else:
                return f"Sorry, I can't convert between {from_unit} and {to_unit}. Try: km↔miles, kg↔lbs, celsius↔fahrenheit, meters↔feet.", state

        # 14. Trivia Questions (Advanced Feature)
        if re.search(r'\b(trivia|quiz|test\s+my\s+knowledge|ask\s+me\s+a\s+question)\b', message_clean):
            if 'trivia_index' not in state:
                state['trivia_index'] = random.randint(0, len(TRIVIA_QUESTIONS) - 1)
            question = TRIVIA_QUESTIONS[state['trivia_index']]
            return f"<b>Trivia Question:</b> {question['q']}", state
        
        # Check trivia answers
        if 'trivia_index' in state:
            question = TRIVIA_QUESTIONS[state['trivia_index']]
            user_answer = message_clean.replace('?', '').strip()
            if user_answer == question['a'] or user_answer in [opt.lower() for opt in question['opt']]:
                if user_answer.lower() == question['a']:
                    response = "🎉 Correct! Well done!"
                    del state['trivia_index']
                    return response, state

        # 15. Riddles (Advanced Feature)
        if re.search(r'\b(riddle|riddles|puzzle|brain\s+teaser)\b', message_clean):
            if 'riddle_index' not in state:
                state['riddle_index'] = random.randint(0, len(RIDDLES) - 1)
            riddle = RIDDLES[state['riddle_index']]
            return f"<b>Riddle:</b> {riddle['riddle']}", state
        
        # Check riddle answers
        if 'riddle_index' in state:
            riddle = RIDDLES[state['riddle_index']]
            user_answer = message_clean.replace('?', '').strip().lower()
            if user_answer == riddle['answer']:
                response = "🎉 You got it! That's the correct answer!"
                del state['riddle_index']
                return response, state
            elif len(user_answer) > 2:  # Don't count single character responses
                return "Not quite! Try again or say 'give me the answer'.", state

        # 16. Famous Quotes (Advanced Feature)
        if re.search(r'\b(quote|quotes|inspire\s+me|inspirational|wisdom)\b', message_clean):
            quote = random.choice(FAMOUS_QUOTES)
            return f"<b>✨ Inspiration for you:</b><br>{quote}", state

        # 17. Number Guessing Game (Advanced Feature)
        if re.search(r'\b(guess|guessing\s+game|play\s+game|number\s+game)\b', message_clean):
            if 'game_number' not in state:
                state['game_number'] = random.randint(1, 100)
                state['game_attempts'] = 0
                return "🎮 <b>Number Guessing Game Started!</b><br>I'm thinking of a number between 1 and 100. Can you guess it?", state
            else:
                try:
                    guess = int(message_clean.strip())
                    state['game_attempts'] += 1
                    target = state['game_number']
                    
                    if guess == target:
                        msg = f"🎉 You got it in {state['game_attempts']} attempts! The number was {target}!"
                        del state['game_number']
                        del state['game_attempts']
                        return msg, state
                    elif guess < target:
                        return f"📈 Higher! Attempt {state['game_attempts']}", state
                    else:
                        return f"📉 Lower! Attempt {state['game_attempts']}", state
                except:
                    return "Please enter a valid number (1-100).", state

        # 18. Chat Statistics (Advanced Feature)
        if re.search(r'\b(stats|statistics|show\s+my\s+stats|chat\s+stats)\b', message_clean):
            stats_msg = RuleChatbot.get_chat_stats(state)
            return stats_msg, state

        # 12. Fallback response
        fallback_responses = [
            "I'm not sure I understand that. Type 'help' to see what I can do!",
            "Interesting... Can you rephrase that? Or type 'help' for guidance.",
            "I am still learning! Try asking me for a joke, to calculate something, or tell me your name."
        ]
        return random.choice(fallback_responses), state


# Web Interface serving HTML and API
HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Aurora | The Rule-Based AI Chatbot</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-color: #0f172a;
            --card-bg: rgba(30, 41, 59, 0.7);
            --border-color: rgba(255, 255, 255, 0.1);
            --primary-grad: linear-gradient(135deg, #6366f1, #8b5cf6);
            --text-primary: #f8fafc;
            --text-secondary: #94a3b8;
            --bubble-user: #6366f1;
            --bubble-bot: #1e293b;
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            font-family: 'Inter', sans-serif;
            background-color: var(--bg-color);
            background-image: radial-gradient(circle at 10% 20%, rgba(99, 102, 241, 0.15) 0%, transparent 40%),
                              radial-gradient(circle at 90% 80%, rgba(139, 92, 246, 0.15) 0%, transparent 40%);
            color: var(--text-primary);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
            overflow: hidden;
        }

        .chat-container {
            width: 100%;
            max-width: 500px;
            height: 700px;
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 24px;
            backdrop-filter: blur(20px);
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.3);
            display: flex;
            flex-direction: column;
            overflow: hidden;
            position: relative;
            animation: fadeIn 0.6s cubic-bezier(0.16, 1, 0.3, 1);
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .chat-header {
            padding: 20px;
            background: linear-gradient(to right, rgba(99, 102, 241, 0.1), rgba(139, 92, 246, 0.1));
            border-bottom: 1px solid var(--border-color);
            display: flex;
            justify-content: space-between;
            align-items: center;
            z-index: 10;
        }

        .bot-info {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .avatar {
            width: 42px;
            height: 42px;
            background: var(--primary-grad);
            border-radius: 12px;
            display: flex;
            justify-content: center;
            align-items: center;
            font-weight: 600;
            font-size: 1.2rem;
            box-shadow: 0 8px 16px rgba(99, 102, 241, 0.3);
            position: relative;
        }

        .avatar::after {
            content: '';
            position: absolute;
            width: 10px;
            height: 10px;
            background: #10b981;
            border: 2px solid var(--bg-color);
            border-radius: 50%;
            bottom: -2px;
            right: -2px;
        }

        .bot-details h2 {
            font-size: 1.1rem;
            font-weight: 600;
            color: var(--text-primary);
        }

        .bot-details p {
            font-size: 0.75rem;
            color: #10b981;
            display: flex;
            align-items: center;
            gap: 4px;
        }

        .reset-btn {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid var(--border-color);
            padding: 8px 12px;
            border-radius: 12px;
            color: var(--text-secondary);
            font-size: 0.8rem;
            cursor: pointer;
            transition: all 0.3s;
        }

        .reset-btn:hover {
            background: rgba(239, 68, 68, 0.2);
            border-color: rgba(239, 68, 68, 0.4);
            color: #fca5a5;
        }

        .chat-messages {
            flex: 1;
            padding: 20px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 16px;
            scroll-behavior: smooth;
        }

        /* Custom Scrollbar */
        .chat-messages::-webkit-scrollbar {
            width: 6px;
        }
        .chat-messages::-webkit-scrollbar-track {
            background: transparent;
        }
        .chat-messages::-webkit-scrollbar-thumb {
            background: rgba(255, 255, 255, 0.1);
            border-radius: 3px;
        }

        .message {
            max-width: 80%;
            padding: 12px 16px;
            border-radius: 16px;
            font-size: 0.9rem;
            line-height: 1.45;
            animation: messageSlide 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards;
            opacity: 0;
            transform: translateY(15px);
            word-wrap: break-word;
        }

        @keyframes messageSlide {
            to { opacity: 1; transform: translateY(0); }
        }

        .message.user {
            background: var(--bubble-user);
            color: #fff;
            align-self: flex-end;
            border-bottom-right-radius: 4px;
        }

        .message.bot {
            background: var(--bubble-bot);
            color: var(--text-primary);
            align-self: flex-start;
            border-bottom-left-radius: 4px;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }

        .typing-indicator-container {
            align-self: flex-start;
            display: none;
            margin-left: 4px;
        }

        .typing-indicator {
            display: flex;
            gap: 4px;
            padding: 12px 16px;
            background: var(--bubble-bot);
            border-radius: 16px;
            border-bottom-left-radius: 4px;
            border: 1px solid rgba(255, 255, 255, 0.05);
            align-items: center;
        }

        .typing-dot {
            width: 6px;
            height: 6px;
            background: var(--text-secondary);
            border-radius: 50%;
            animation: bounce 1.4s infinite ease-in-out both;
        }

        .typing-dot:nth-child(1) { animation-delay: -0.32s; }
        .typing-dot:nth-child(2) { animation-delay: -0.16s; }
        .typing-dot:nth-child(3) { animation-delay: 0s; }

        @keyframes bounce {
            0%, 80%, 100% { transform: scale(0.3); opacity: 0.5; }
            40% { transform: scale(1); opacity: 1; }
        }

        .chat-input-area {
            padding: 20px;
            border-top: 1px solid var(--border-color);
            background: rgba(15, 23, 42, 0.4);
            display: flex;
            gap: 12px;
        }

        .input-box {
            flex: 1;
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid var(--border-color);
            padding: 14px 18px;
            border-radius: 14px;
            color: var(--text-primary);
            font-size: 0.9rem;
            outline: none;
            transition: all 0.3s;
        }

        .input-box::placeholder {
            color: var(--text-secondary);
        }

        .input-box:focus {
            border-color: #6366f1;
            background: rgba(255, 255, 255, 0.08);
            box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.15);
        }

        .send-btn {
            background: var(--primary-grad);
            border: none;
            color: #fff;
            padding: 0 20px;
            border-radius: 14px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.3s;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 4px 12px rgba(99, 102, 241, 0.2);
        }

        .send-btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(99, 102, 241, 0.3);
        }

        .send-btn:active {
            transform: translateY(0);
        }

        .feature-badge {
            display: inline-block;
            background: linear-gradient(135deg, #f59e0b, #ec4899);
            color: white;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.7rem;
            font-weight: 600;
            margin-left: 8px;
            animation: pulse 2s infinite;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.7; }
        }

        .quick-features {
            display: flex;
            gap: 8px;
            padding: 12px 20px;
            border-top: 1px solid var(--border-color);
            border-bottom: 1px solid var(--border-color);
            background: rgba(99, 102, 241, 0.05);
            flex-wrap: wrap;
            justify-content: center;
        }

        .feature-btn {
            background: rgba(99, 102, 241, 0.2);
            border: 1px solid rgba(99, 102, 241, 0.3);
            color: #a5b4fc;
            padding: 6px 12px;
            border-radius: 12px;
            font-size: 0.75rem;
            cursor: pointer;
            transition: all 0.3s;
            white-space: nowrap;
        }

        .feature-btn:hover {
            background: rgba(99, 102, 241, 0.4);
            border-color: #6366f1;
            color: #fff;
        }
    </style>
</head>
<body>
    <div class="chat-container">
        <div class="chat-header">
            <div class="bot-info">
                <div class="avatar">🤖</div>
                <div class="bot-details">
                    <h2>Aurora <span class="feature-badge">Advanced</span></h2>
                    <p>● Online & Ready</p>
                </div>
            </div>
            <button class="reset-btn" id="resetBtn">Reset</button>
        </div>

        <div class="chat-messages" id="chatMessages">
            <div class="message bot">
                Hello! I am Aurora, your pattern-matching rule-based assistant. 
                Type <b>help</b> to see what I can do!
            </div>
        </div>

        <div class="quick-features">
            <button class="feature-btn" onclick="quickSend('Tell me a joke')">😄 Joke</button>
            <button class="feature-btn" onclick="quickSend('Give me a quote')">✨ Quote</button>
            <button class="feature-btn" onclick="quickSend('Ask me a trivia question')">🧠 Trivia</button>
            <button class="feature-btn" onclick="quickSend('Give me a riddle')">🔮 Riddle</button>
            <button class="feature-btn" onclick="quickSend('Play guessing game')">🎮 Game</button>
            <button class="feature-btn" onclick="quickSend('Show my stats')">📊 Stats</button>
        </div>

        <div class="typing-indicator-container" id="typingContainer">
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>

        <div class="chat-input-area">
            <input type="text" class="input-box" id="messageInput" placeholder="Send a message..." autocomplete="off">
            <button class="send-btn" id="sendBtn">Send</button>
        </div>
    </div>

    <script>
        // Quick feature sender
        function quickSend(message) {
            document.getElementById('messageInput').value = message;
            handleSend();
        }

        // Web Audio Synth for interactive sounds
        let audioCtx;
        function initAudio() {
            if (!audioCtx) {
                audioCtx = new (window.AudioContext || window.webkitAudioContext)();
            }
            if (audioCtx.state === 'suspended') {
                audioCtx.resume();
            }
        }

        function playSound(type) {
            try {
                initAudio();
                const osc = audioCtx.createOscillator();
                const gain = audioCtx.createGain();
                
                osc.connect(gain);
                gain.connect(audioCtx.destination);
                
                if (type === 'send') {
                    osc.type = 'sine';
                    osc.frequency.setValueAtTime(800, audioCtx.currentTime);
                    osc.frequency.exponentialRampToValueAtTime(1200, audioCtx.currentTime + 0.08);
                    gain.gain.setValueAtTime(0.1, audioCtx.currentTime);
                    gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.08);
                    osc.start();
                    osc.stop(audioCtx.currentTime + 0.08);
                } else if (type === 'receive') {
                    osc.type = 'triangle';
                    osc.frequency.setValueAtTime(450, audioCtx.currentTime);
                    osc.frequency.exponentialRampToValueAtTime(300, audioCtx.currentTime + 0.1);
                    gain.gain.setValueAtTime(0.15, audioCtx.currentTime);
                    gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.1);
                    osc.start();
                    osc.stop(audioCtx.currentTime + 0.1);
                } else if (type === 'reset') {
                    osc.type = 'sine';
                    osc.frequency.setValueAtTime(600, audioCtx.currentTime);
                    osc.frequency.exponentialRampToValueAtTime(150, audioCtx.currentTime + 0.25);
                    gain.gain.setValueAtTime(0.1, audioCtx.currentTime);
                    gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.25);
                    osc.start();
                    osc.stop(audioCtx.currentTime + 0.25);
                }
            } catch (e) {
                console.log("Audio not supported or interaction deferred");
            }
        }

        const chatMessages = document.getElementById('chatMessages');
        const messageInput = document.getElementById('messageInput');
        const sendBtn = document.getElementById('sendBtn');
        const resetBtn = document.getElementById('resetBtn');
        const typingContainer = document.getElementById('typingContainer');

        let chatState = {};

        function appendMessage(text, isUser = false) {
            const msg = document.createElement('div');
            msg.className = `message ${isUser ? 'user' : 'bot'}`;
            msg.innerHTML = text;
            chatMessages.appendChild(msg);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        }

        function handleSend() {
            const val = messageInput.value.trim();
            if (!val) return;

            appendMessage(val, true);
            messageInput.value = '';
            playSound('send');

            // Show typing indicator
            typingContainer.style.display = 'block';
            chatMessages.scrollTop = chatMessages.scrollHeight;

            // Call local API
            fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: val,
                    state: chatState
                })
            })
            .then(res => res.json())
            .then(data => {
                // Simulate human delay slightly (between 400ms and 900ms)
                setTimeout(() => {
                    typingContainer.style.display = 'none';
                    appendMessage(data.response, false);
                    chatState = data.state;
                    playSound('receive');
                }, 400 + Math.random() * 500);
            })
            .catch(err => {
                setTimeout(() => {
                    typingContainer.style.display = 'none';
                    appendMessage("Oops, I lost connection to my Python backend server!", false);
                }, 500);
            });
        }

        sendBtn.addEventListener('click', handleSend);
        messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') handleSend();
        });

        resetBtn.addEventListener('click', () => {
            chatState = {};
            chatMessages.innerHTML = `
                <div class="message bot">
                    Session reset. What would you like to talk about now? Type <b>help</b> for ideas.
                </div>
            `;
            playSound('reset');
        });
    </script>
</body>
</html>
"""

class HTTPChatHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Suppress request logging to keep backend console clean
        return

    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path == "/api/chat":
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            
            try:
                data = json.loads(post_data.decode("utf-8"))
                user_msg = data.get("message", "")
                state = data.get("state", {})
                
                reply, updated_state = RuleChatbot.respond(user_msg, state)
                
                response_bytes = json.dumps({
                    "response": reply,
                    "state": updated_state
                }).encode("utf-8")
                
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(response_bytes)
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(str(e).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()


def run_cli_mode():
    state = {}
    print("\033[95m" + "=" * 55 + "\033[0m")
    print("\033[96m" + "     AURORA | Interactive Rule-Based Python Chatbot" + "\033[0m")
    print("\033[90m" + "       Type 'exit' or 'quit' to close the program." + "\033[0m")
    print("\033[90m" + "       Type 'help' to check chatbot capabilities." + "\033[0m")
    print("\033[95m" + "=" * 55 + "\033[0m")
    
    print("\n\033[94mAurora:\033[0m Hello! I am Aurora. What's your name or how can I help you today?")
    
    while True:
        try:
            user_input = input("\n\033[92mYou:\033[0m ")
        except (KeyboardInterrupt, EOFError):
            print("\n\033[94mAurora:\033[0m Goodbye! Have a nice day!")
            break
            
        if not user_input.strip():
            continue
            
        reply, state = RuleChatbot.respond(user_input, state)
        
        # Clean HTML tags for terminal presentation
        reply_terminal = re.sub(r'<br\s*/?>', '\n', reply)
        reply_terminal = re.sub(r'</?b>', '**', reply_terminal)
        
        # Fake typing effect for terminal aesthetics
        print("\033[94mAurora:\033[0m ", end="", flush=True)
        # Fast write out
        for char in reply_terminal:
            print(char, end="", flush=True)
        print()
        
        if re.search(r'\b(bye|goodbye|see\s+you|exit|quit)\b', user_input.lower()):
            break


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        run_cli_mode()
    else:
        # Default to web app mode
        PORT = 8000
        handler = HTTPChatHandler
        
        # Allow reusing address
        socketserver.TCPServer.allow_reuse_address = True
        
        print("\033[95m" + "=" * 55 + "\033[0m")
        print("\033[96m" + "     AURORA | Launching Local Web UI Chatbot Server" + "\033[0m")
        print("\033[92m" + f"     Server started at: http://localhost:{PORT}" + "\033[0m")
        print("\033[90m" + "     To run in the command line terminal instead, use:" + "\033[0m")
        print("\033[93m" + "     python chatbot.py --cli" + "\033[0m")
        print("\033[95m" + "=" * 55 + "\033[0m")
        
        try:
            import threading
            with socketserver.TCPServer(("", PORT), handler) as httpd:
                # Open browser asynchronously in a background thread to prevent blocking
                threading.Thread(target=webbrowser.open, args=(f"http://localhost:{PORT}",), daemon=True).start()
                httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server. Goodbye!")
        except Exception as e:
            print(f"Error starting web server: {e}")
            print("Switching to terminal CLI mode fallback...")
            run_cli_mode()


if __name__ == "__main__":
    main()
