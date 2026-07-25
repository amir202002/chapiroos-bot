import requests
import json
import time
import logging
import urllib3
import os

# Suppress SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Bot configuration - use environment variable for Railway
BOT_TOKEN = os.getenv('BOT_TOKEN', '8829624078:AAGoRXE3_Dp8jJ6ArCu7sePAEyEk68FvpTk')
CHANNEL_ID = '@chapiroosN'
API_URL = f'https://api.telegram.org/bot{BOT_TOKEN}'

# Counter file
COUNTER_FILE = 'counter.txt'

# User states
user_states = {}

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def get_next_number():
    """Get next queue number"""
    try:
        if os.path.exists(COUNTER_FILE):
            with open(COUNTER_FILE, 'r') as f:
                count = int(f.read().strip())
        else:
            count = 0
    except:
        count = 0
    
    count += 1
    
    with open(COUNTER_FILE, 'w') as f:
        f.write(str(count))
    
    return count

def api_call(method, params=None):
    """Make API call to Telegram"""
    url = f'{API_URL}/{method}'
    
    try:
        if params:
            r = requests.post(url, json=params, timeout=30, verify=False)
        else:
            r = requests.get(url, timeout=30, verify=False)
        return r.json()
    except Exception as e:
        logger.error(f"API call error: {e}")
        return None

def send_message(chat_id, text, reply_markup=None):
    """Send message to chat"""
    params = {
        'chat_id': chat_id,
        'text': text
    }
    if reply_markup:
        params['reply_markup'] = reply_markup
    
    return api_call('sendMessage', params)

def get_updates(offset=None):
    """Get updates from Telegram"""
    params = {'timeout': 30}
    if offset:
        params['offset'] = offset
    
    return api_call('getUpdates', params)

def handle_start(chat_id, user_id):
    """Handle /start command"""
    user_states[user_id] = {'state': 'waiting_name'}
    
    send_message(chat_id, 
        "👋 سلام! به ربات ثبت‌نام خوش آمدید!\n\n"
        "لطفاً نام و نام خانوادگی خود را وارد کنید:"
    )
    logger.info(f"User {user_id} started registration")

def handle_message(chat_id, user_id, text):
    """Handle text messages"""
    if user_id not in user_states:
        return
    
    state = user_states[user_id]
    
    if state.get('state') == 'waiting_name':
        # Store name and ask for phone
        user_states[user_id] = {'state': 'waiting_phone', 'name': text}
        
        # Create keyboard with share phone button
        reply_markup = {
            'keyboard': [[{'text': '📱 اشتراک‌گذاری شماره', 'request_contact': True}]],
            'one_time_keyboard': True,
            'resize_keyboard': True
        }
        
        send_message(chat_id, 
            f"✅ نام: {text}\n\n"
            "لطفاً شماره تماس خود را ارسال کنید\n"
            "(از دکمه زیر استفاده کنید):",
            reply_markup=reply_markup
        )
        logger.info(f"User {user_id} provided name: {text}")
    
    elif state.get('state') == 'waiting_phone':
        # Store phone and get queue number
        name = state['name']
        phone = text
        queue_number = get_next_number()
        
        # Format message for channel
        channel_message = (
            f"🎫 شماره نوبت: {queue_number}\n"
            f"👤 نام و نام خانوادگی: {name}\n"
            f"📱 شماره تماس: {phone}"
        )
        
        # Post to channel
        result = send_message(CHANNEL_ID, channel_message)
        if result and result.get('ok'):
            send_message(chat_id,
                f"✅ اطلاعات شما با موفقیت ثبت شد!\n\n"
                f"🎫 شماره نوبت شما: {queue_number}\n"
                f"👤 نام: {name}\n"
                f"📱 شماره: {phone}\n\n"
                "ممنون از ثبت‌نام شما! 🎉"
            )
            logger.info(f"User {user_id} registered: {name} - {phone} - Queue: {queue_number}")
        else:
            send_message(chat_id, "❌ خطا در ثبت اطلاعات. لطفاً دوباره تلاش کنید.")
            logger.error(f"Error posting to channel: {result}")
        
        # Clear user state
        del user_states[user_id]

def handle_contact(chat_id, user_id, contact):
    """Handle contact messages"""
    if user_id not in user_states:
        return
    
    state = user_states[user_id]
    if state.get('state') != 'waiting_phone':
        return
    
    # Get phone from contact and get queue number
    phone = contact.get('phone_number', '')
    name = state['name']
    queue_number = get_next_number()
    
    # Format message for channel
    channel_message = (
        f"🎫 شماره نوبت: {queue_number}\n"
        f"👤 نام و نام خانوادگی: {name}\n"
        f"📱 شماره تماس: {phone}"
    )
    
    # Post to channel
    result = send_message(CHANNEL_ID, channel_message)
    if result and result.get('ok'):
        send_message(chat_id,
            f"✅ اطلاعات شما با موفقیت ثبت شد!\n\n"
            f"🎫 شماره نوبت شما: {queue_number}\n"
            f"👤 نام: {name}\n"
            f"📱 شماره: {phone}\n\n"
            "ممنون از ثبت‌نام شما! 🎉"
        )
        logger.info(f"User {user_id} registered with contact: {name} - {phone} - Queue: {queue_number}")
    else:
        send_message(chat_id, "❌ خطا در ثبت اطلاعات. لطفاً دوباره تلاش کنید.")
        logger.error(f"Error posting to channel: {result}")
    
    # Clear user state
    del user_states[user_id]

def main():
    """Main loop"""
    print("🤖 Bot started!")
    print(f"📢 Channel: {CHANNEL_ID}")
    print("⏳ Waiting for messages...")
    
    offset = None
    
    while True:
        try:
            updates = get_updates(offset)
            
            if updates and updates.get('ok'):
                for update in updates.get('result', []):
                    offset = update['update_id'] + 1
                    
                    message = update.get('message')
                    if not message:
                        continue
                    
                    chat_id = message['chat']['id']
                    user_id = message['from']['id']
                    
                    # Handle /start command
                    if message.get('text', '').startswith('/start'):
                        handle_start(chat_id, user_id)
                    
                    # Handle contact messages
                    elif message.get('contact'):
                        handle_contact(chat_id, user_id, message['contact'])
                    
                    # Handle text messages
                    elif message.get('text'):
                        handle_message(chat_id, user_id, message['text'])
            
            time.sleep(1)
            
        except KeyboardInterrupt:
            print("\n🛑 Bot stopped!")
            break
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
            time.sleep(5)

if __name__ == '__main__':
    main()
