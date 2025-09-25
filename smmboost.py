import os
import random
import string
import uuid
import requests
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import requests
import json
import sys
import os
import platform
import re
import threading
import requests as rq
import requests as rq
import threading
from concurrent.futures import ThreadPoolExecutor
import time, random

# Softer ANSI colors
blue = "\033[34m"     # dark blue
red = "\033[31m"      # dark red
yellow = "\033[33m"   # dark yellow
green = "\033[32m"    # green
reset = "\033[0m"
orange = "\033[38;5;208m"  # candy-orange-like
file_lock = threading.Lock()
purple = "\033[1;35m"
violet_chu = "\033[1;35m"
darkblue = "\033[34m"
green = "\033[1;32m"
RED = "\033[1;31m"
YELLOW = "\033[1;33m"
SKYBLUE = "\033[1;36m"
BLUE = "\033[1;34m"
LIGHTBLUE = "\033[38;5;81m"
hotpink = "\033[38;5;197m"
light_magenta = "\033[38;5;174m"
WHITE = "\033[1;37m"
lavender = "\033[38;5;189m"
rasp = "\033[38;5;22m"
DARKBLUE = "\033[34m"
GREEN = "\033[1;32m"
white = "\033[1;37m"
# Define colors
RED = "\033[1;31m"
GREEN = "\033[1;32m"
YELLOW = "\033[1;33m"
BLUE = "\033[1;34m"
WHITE = "\033[1;37m"
RESET = "\033[0m"

def resolve_pfbid_to_numeric(post_url, ua):
    """
    Resolve a pfbid or share URL to numeric post ID.
    """
    headers = {
        "User-Agent": ua,
        "Accept": "text/html"
    }

    try:
        response = requests.get(post_url, headers=headers, timeout=10, allow_redirects=True)
        html = response.text

        # Look for numeric post ID in meta tags or JS
        match = re.search(r'/posts/(\d+)', html)
        if match:
            return match.group(1)

        match = re.search(r'"postID":"(\d+)"', html)
        if match:
            return match.group(1)

        # fallback: return original URL if not found
        return post_url

    except Exception as e:
        print(f"Error resolving pfbid: {e}")
        return post_url
    
def extract_user_id_prof(url, ua=None, access_token=None):
    """
    Extract numeric user ID from a Facebook profile URL.
    Supports numeric ID URLs and username URLs.
    If a username is used, a Graph API request is made to get numeric ID.
    """
    url = url.strip()
    
    # First, try numeric ID in profile.php?id= or ?id=
    match = re.search(r'id=(\d+)|profile\.php\?id=(\d+)', url)
    if match:
        return match.group(1) or match.group(2)
    
    # Try extracting from /{username} format
    match = re.search(r'facebook\.com/([\w\.]+)', url)
    if match:
        username = match.group(1)
        # If access_token provided, try Graph API lookup
        if access_token:
            headers = {"User-Agent": ua} if ua else {}
            try:
                resp = requests.get(f'https://graph.facebook.com/{username}?access_token={access_token}', headers=headers, timeout=10)
                data = resp.json()
                if "id" in data:
                    return data["id"]
            except Exception:
                return None
        else:
            # If no access_token, return username as fallback (won't work for reactions that need numeric ID)
            return username
    
    return None

def extract_facebook_uid_url(fb_url):
    fb_url = fb_url.strip()
    parsed = urlparse(fb_url)
    query = parse_qs(parsed.query)

    # Get comment_id if present
    comment_id = query.get("comment_id", [None])[0]

    # Case 1: /posts/{id or pfbid}/
    match = re.search(r'/posts/([\w\d]+)', fb_url)
    if match:
        post_id = match.group(1)
        if comment_id:
            return f"{post_id}_{comment_id}"
        return post_id

    # Case 2: /share/v/{code}/
    match = re.search(r'/share/v/([\w\d]+)', fb_url)
    if match:
        post_id = match.group(1)
        if comment_id:
            return f"{post_id}_{comment_id}"
        return post_id

    # Case 3: permalink.php?story_fbid=...&id=...
    if "story_fbid" in query:
        post_id = query["story_fbid"][0]
        if comment_id:
            return f"{post_id}_{comment_id}"
        return post_id

    # Case 4: numeric post ID fallback
    match = re.search(r'/(\d{10,})', fb_url)
    if match:
        post_id = match.group(1)
        if comment_id:
            return f"{post_id}_{comment_id}"
        return post_id

    return None

def clear_screen():
    # Works on Windows and Unix, and clears scrollback buffer
    if os.name == 'nt':
        os.system('cls')
        print("\033[3J", end='')  # clears scrollback buffer in Windows terminal
    else:
        os.system('clear')
        print("\033[3J", end='')  # clears scrollback buffer in Unix terminal

def extract_post_ids_v1(url):
    group_pattern = r'groups/(\d+)/permalink/(\d+)/'
    post_pattern = r'(\d+)/posts/(\d+)/'
    photo_pattern = r'fbid=(\d+)'

    group_match = re.search(group_pattern, url)
    post_match = re.search(post_pattern, url)
    photo_match = re.search(photo_pattern, url)

    if group_match:
        group_id, post_id = group_match.groups()
        return f"{group_id}_{post_id}"
    elif post_match:
        group_id, post_id = post_match.groups()
        return f"{group_id}_{post_id}"
    elif photo_match:
        photo_id = photo_match.group(1)
        return photo_id
    else:
        return None 
    
def get_combined_data(url):
    """
    Fetch the response from the given URL and extract the `actrs` number and `post_id`.
    Combine these values and return the result.

    Args:
        url (str): The URL to fetch data from.

    Returns:
        str: The combined string of `actrs` number and `post_id`, or an error message.
    """
    headers = {
        'User-Agent': "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
        'Accept': "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        'cache-control': "max-age=0",
        'dpr': "2",
        'viewport-width': "980",
        'sec-ch-ua': "\"Google Chrome\";v=\"131\", \"Chromium\";v=\"131\", \"Not_A Brand\";v=\"24\"",
        'sec-ch-ua-mobile': "?0",
        'sec-ch-ua-platform': "\"Linux\"",
        'sec-ch-ua-platform-version': "\"\"",
        'sec-ch-ua-model': "\"\"",
        'sec-ch-ua-full-version-list': "\"Google Chrome\";v=\"131.0.6778.104\", \"Chromium\";v=\"131.0.6778.104\", \"Not_A Brand\";v=\"24.0.0.0\"",
        'sec-ch-prefers-color-scheme': "light",
        'upgrade-insecure-requests': "1",
        'sec-fetch-site': "same-origin",
        'sec-fetch-mode': "navigate",
        'sec-fetch-user': "?1",
        'sec-fetch-dest': "document",
        'accept-language': "en-US,en;q=0.9",
        'priority': "u=0, i",
        'Cookie': "sb=fuZTZ8Zyl9dXj5TFodlxDrGD; dpr=2; wd=980x1628; datr=fuZTZxL-gtbBjTkfeBq-VVDZ"
    }

    try:
        response = requests.get(url, headers=headers).text

        # Extract `actrs` number
        actrs_match = re.search(r'"actrs\\":\\"(\d+)\\"', response)
        actrs_number = actrs_match.group(1) if actrs_match else None

        # Extract `post_id`
        post_id_match = response.split('"post_id":"')[1].split('"')[0] if '"post_id":"' in response else None

        if actrs_number and post_id_match:
            return f"{actrs_number}_{post_id_match}"
        elif not actrs_number:
            return "actrs number not found!"
        elif not post_id_match:
            return "post_id not found!"

    except Exception as e:
        return f"An error occurred: {str(e)}"

def print_overview():
    logo()
    reset = "\033[0m"
    """Show stored accounts & pages overview."""
    # Make sure files exist
    for path in ['/sdcard/boostphere/FRAACCOUNT.txt',
                 '/sdcard/boostphere/FRAPAGES.txt',
                 '/sdcard/boostphere/RPWACCOUNT.txt',
                 '/sdcard/boostphere/RPWPAGES.txt']:
        open(path, 'a').close()

    # Count accounts and pages
    total_accounts, total_pages = count_tokens('/sdcard/boostphere/FRAACCOUNT.txt',
                                               '/sdcard/boostphere/FRAPAGES.txt')
    total_account_rpw, total_pages_rpw = count_tokens('/sdcard/boostphere/RPWACCOUNT.txt',
                                                      '/sdcard/boostphere/RPWPAGES.txt')

    print(f"""
      {blue}──────────────────────────────────────────────────────────────{reset}
                 {blue}OVERVIEW OF STORED ACCOUNT & PAGES💫{reset}
          
                            {red}FRA ACCOUNT{reset} : {yellow}{total_accounts}{reset}
                            {red}FRA PAGES{reset}   : {yellow}{total_pages}{reset}
                            {red}RPW ACCOUNT{reset} : {yellow}{total_account_rpw}{reset}
                            {red}RPW PAGES{reset}   : {yellow}{total_pages_rpw}{reset}
      {blue}──────────────────────────────────────────────────────────────{reset}
    """)
    
def logo():
    clear_screen()
    logo = [
        "       ███████╗ ██████╗     ████████╗ ██████╗  ██████╗ ██╗       ",
        "       ██╔════╝ ██╔══██╗    ╚══██╔══╝██╔═══██╗██╔═══██╗██║       ",
        "       █████╗   ██████╔╝       ██║   ██║   ██║██║   ██║██║       ",
        "       ██╔══╝   ██╔══██╗       ██║   ██║   ██║██║   ██║██║       ",
        "       ██║      ██████╔╝       ██║   ╚██████╔╝╚██████╔╝███████╗   ",
        "       ╚═╝      ╚═════╝        ╚═╝    ╚═════╝  ╚═════╝ ╚══════╝   "
    ]

    contact = "Contact: @SafeBoosting | Telegram: t.me/SafeBoosting"

    # compute box width based on longest line
    box_width = max(len(line) for line in logo + [contact]) + 4  # some padding

    print("╔" + "═" * box_width + "╗")
    print("║" + " " * box_width + "║")

    for line in logo:
        # center each line inside the box
        print("║" + line.center(box_width) + "║")

    print("║" + " " * box_width + "║")
    print("║" + contact.center(box_width) + "║")
    print("╚" + "═" * box_width + "╝")

def show_account():
    """
    Ensure account/page files exist, count their entries, 
    and display an overview with the logo.
    """
    # Paths of the files
    paths = {
        "FRA_ACCOUNT": '/sdcard/boostphere/FRAACCOUNT.txt',
        "FRA_PAGES": '/sdcard/boostphere/FRAPAGES.txt',
        "RPW_ACCOUNT": '/sdcard/boostphere/RPWACCOUNT.txt',
        "RPW_PAGES": '/sdcard/boostphere/RPWPAGES.txt'
    }

    # Ensure files exist
    for path in paths.values():
        open(path, 'a').close()

    # Count accounts/pages
    total_accounts, total_pages = count_tokens(paths["FRA_ACCOUNT"], paths["FRA_PAGES"])
    total_account_rpw, total_pages_rpw = count_tokens(paths["RPW_ACCOUNT"], paths["RPW_PAGES"])

    # Display
    print_overview()
    print(f"""
                 OVERVIEW OF STORED ACCOUNT & PAGES💫
          
                            FRA ACCOUNT : {total_accounts}
                            FRA PAGES   : {total_pages}
                            RPW ACCOUNT : {total_account_rpw}
                            RPW PAGES   : {total_pages_rpw}
      ───────────────────────────────────────────────────────────────
    """)

    # Return counts in case needed
    return total_accounts, total_pages, total_account_rpw, total_pages_rpw

def count_tokens(accounts_file, pages_file):
    """Count the number of accounts and pages stored in the respective files."""
    total_accounts = 0
    total_pages = 0

    try:
        with open(accounts_file, 'r') as af:
            total_accounts = sum(1 for line in af if line.strip())  # Count non-empty lines
    except FileNotFoundError:
        print(f"Account file not found: {accounts_file}")

    try:
        with open(pages_file, 'r') as pf:
            total_pages = sum(1 for line in pf if line.strip())  # Count non-empty lines
    except FileNotFoundError:
        print(f"Page file not found: {pages_file}")

    return total_accounts, total_pages

def user_agentv1():
    """Generates a random realistic User-Agent for desktop or mobile (Android/iOS)."""

    if random.choice([True, False]):  # 50% chance mobile
        # ─────────── Mobile ─────────── #
        android_versions = ["8.1.0", "9", "10", "11", "12", "13", "14"]
        ios_versions = ["14_0", "15_0", "16_0", "17_0", "17_5"]
        
        if random.choice([True, False]):  # Android (Chrome)
            chrome_major = random.randint(100, 124)
            chrome_minor = random.randint(0, 5)
            build = random.randint(4000, 5999)
            patch = random.randint(40, 150)
            android_version = random.choice(android_versions)
            return (
                f"Mozilla/5.0 (Linux; Android {android_version}; Mobile) "
                f"AppleWebKit/537.36 (KHTML, like Gecko) "
                f"Chrome/{chrome_major}.{chrome_minor}.{build}.{patch} "
                f"Mobile Safari/537.36"
            )
        else:  # iOS (Safari)
            ios_version = random.choice(ios_versions)
            webkit_version = random.randint(600, 999)
            safari_version = random.randint(14, 17)
            return (
                f"Mozilla/5.0 (iPhone; CPU iPhone OS {ios_version.replace('_', '_')} like Mac OS X) "
                f"AppleWebKit/{webkit_version}.1.15 (KHTML, like Gecko) "
                f"Version/{safari_version}.0 Mobile/15E148 Safari/{webkit_version}.1"
            )
    else:
        # ─────────── Desktop ─────────── #
        chrome_major = random.randint(100, 124)
        chrome_minor = random.randint(0, 5)
        build = random.randint(4000, 5999)
        patch = random.randint(40, 150)
        webkit_version = 537  # Chrome desktop mostly uses 537.36
        windows_version = random.choice(["8.1", "10.0", "11.0"])
        return (
            f"Mozilla/5.0 (Windows NT {windows_version}; Win64; x64) "
            f"AppleWebKit/{webkit_version}.36 (KHTML, like Gecko) "
            f"Chrome/{chrome_major}.{chrome_minor}.{build}.{patch} "
            f"Safari/{webkit_version}.36"
        )

def generate_user_agent():
    ua_dict = {
        "Huawei": [
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=3.0,width=1080,height=2400};FBLC/en_PH;FBRV/0;FBCR/Smart;FBMF/Huawei;FBBD/Huawei;FBPN/com.facebook.katana;FBDV/CHA-AL80;FBSV/11;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=441,width=1200,height=2640};FBLC/tl_PH;FBRV/0;FBCR/Huawei;FBMF/Huawei;FBBD/Huawei;FBPN/com.facebook.katana;FBDV/ELS-NX9;FBSV/Android 10;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=422,width=1080,height=2340};FBLC/tl_PH;FBRV/0;FBCR/Huawei;FBMF/Huawei;FBBD/Huawei;FBPN/com.facebook.katana;FBDV/ELE-L29;FBSV/Android 10;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=395,width=1084,height=2412};FBLC/tl_PH;FBRV/0;FBCR/Huawei;FBMF/Huawei;FBBD/Huawei;FBPN/com.facebook.katana;FBDV/BLK-LX9;FBSV/HarmonyOS 4.2;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=412,width=1080,height=2340};FBLC/tl_PH;FBRV/0;FBCR/Huawei;FBMF/Huawei;FBBD/Huawei;FBPN/com.facebook.katana;FBDV/YAL-L61;FBSV/Android 10;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=538,width=1440,height=3120};FBLC/tl_PH;FBRV/0;FBCR/Huawei;FBMF/Huawei;FBBD/Huawei;FBPN/com.facebook.katana;FBDV/LYA-L29;FBSV/Android 9;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=450,width=1228,height=2700};FBLC/tl_PH;FBRV/0;FBCR/Huawei;FBMF/Huawei;FBBD/Huawei;FBPN/com.facebook.katana;FBDV/JAD-LX9;FBSV/HarmonyOS 2.0;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=408,width=1080,height=2240};FBLC/en_US;FBRV/0;FBCR/Huawei;FBMF/Huawei;FBBD/Huawei;FBPN/com.facebook.katana;FBDV/CLT-L29;FBSV/Android 10;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=409,width=1080,height=2340};FBLC/en_US;FBRV/0;FBCR/Huawei;FBMF/Huawei;FBBD/Huawei;FBPN/com.facebook.katana;FBDV/INE-LX1;FBSV/Android 9;FBOP/1;FBCA/arm64-v8a]"
        ],
        "Vivo": [
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=3.0,width=1080,height=2376};FBLC/tl_PH;FBRV/0;FBCR/Smart;FBMF/Vivo;FBBD/Vivo;FBPN/com.facebook.katana;FBDV/V2158;FBSV/12;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=2.5,width=720,height=1608};FBLC/en_PH;FBRV/0;FBCR/Smart;FBMF/Vivo;FBBD/Vivo;FBPN/com.facebook.katana;FBDV/V2420;FBSV/14;FBOP/1;FBCA/arm64-v8a]"
        ],
        "Samsung": [
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=4.0,width=1440,height=3120};FBLC/en_PH;FBRV/0;FBCR/Smart;FBMF/Samsung;FBBD/Samsung;FBPN/com.facebook.katana;FBDV/SM-S938B;FBSV/15;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=4.0,width=1440,height=3120};FBLC/tl_PH;FBRV/0;FBCR/Smart;FBMF/Samsung;FBBD/Samsung;FBPN/com.facebook.katana;FBDV/SM-S938B;FBSV/15;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=3.5,width=1080,height=2340};FBLC/en_PH;FBRV/0;FBCR/Smart;FBMF/Samsung;FBBD/Samsung;FBPN/com.facebook.katana;FBDV/SM-S721B;FBSV/14;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=3.5,width=1080,height=2340};FBLC/tl_PH;FBRV/0;FBCR/Smart;FBMF/Samsung;FBBD/Samsung;FBPN/com.facebook.katana;FBDV/SM-A566;FBSV/15;FBOP/1;FBCA/arm64-v8a]"
        ],
        "Xiaomi": [
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=3.0,width=1080,height=2340};FBLC/en_PH;FBRV/0;FBCR/Smart;FBMF/Xiaomi;FBBD/Xiaomi;FBPN/com.facebook.katana;FBDV/POCOM7_4G;FBSV/15;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/527.0.0.47.99;FBBV/777654321;FBDM/{density=3.0,width=1080,height=2340};FBLC/en_US;FBRV/0;FBCR/Smart;FBMF/Xiaomi;FBBD/Poco;FBPN/com.facebook.katana;FBDV/Poco M7 Plus;FBSV/15;FBOP/1;FBCA/arm64-v8a:;]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=3.0,width=1080,height=2340};FBLC/en_PH;FBRV/0;FBCR/Smart;FBMF/Xiaomi;FBBD/Redmi;FBPN/com.facebook.katana;FBDV/Redmi 15 4G;FBSV/15;FBOP/2;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=2.0,width=720,height=1600};FBLC/en_PH;FBRV/0;FBCR/Smart;FBMF/Infinix;FBBD/Infinix;FBPN/com.facebook.katana;FBDV/25078RA3EA;FBSV/15;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=396,width=1080,height=2460};FBLC/en_PH;FBRV/0;FBCR/Xiaomi;FBMF/Xiaomi;FBBD/Xiaomi;FBPN/com.facebook.katana;FBDV/24049RN28L;FBSV/Android 14;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=260,width=720,height=1640};FBLC/tl_PH;FBRV/0;FBCR/Xiaomi;FBMF/Xiaomi;FBBD/Xiaomi;FBPN/com.facebook.katana;FBDV/RedmiA5;FBSV/Android 15;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=522,width=1440,height=3200};FBLC/tl_PH;FBRV/0;FBCR/Xiaomi;FBMF/Xiaomi;FBBD/Xiaomi;FBPN/com.facebook.katana;FBDV/Xiaomi15Ultra;FBSV/Android 15;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=395,width=1080,height=2400};FBLC/tl_PH;FBRV/0;FBCR/Xiaomi;FBMF/Xiaomi;FBBD/Xiaomi;FBPN/com.facebook.katana;FBDV/RedmiNote14S;FBSV/Android 15;FBOP/1;FBCA/arm64-v8a]",
            "[FBAN/FB4A;FBAV/526.1.0.66.75;FBBV/464219463;FBDM/{density=206,width=1200,height=1920};FBLC/tl_PH;FBRV/0;FBCR/Xiaomi;FBMF/Xiaomi;FBBD/Xiaomi;FBPN/com.facebook.katana;FBDV/BlackSharkPad6;FBSV/Android 14;FBOP/1;FBCA/arm64-v8a]"
        ]
    }

    # Pick a random brand first
    all_uas = [ua for ua_list in ua_dict.values() for ua in ua_list]
    # Then pick a random UA from that brand
    return random.choice(all_uas)

import random
import string

def random_string(length):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

def generate_user_agent_ph():
    brands = {
        "Huawei": ["NEN-LX1", "DUB-LX2", "ANE-LX2J", "VOG-L29", "P40 Lite", "Mate 30 Pro", "Nova 7i", "Y9a", "P30 Lite", "Mate 20 Pro",
                   "P40", "P40 Pro", "Mate 40", "Mate 40 Pro", "Nova 8", "Y9s", "Honor 20", "Honor 20 Pro"],
        "Vivo": ["V2130", "Y91C", "V2027", "Y20", "Y12s", "V21e", "Y33s", "V23", "Y76", "V25 Pro",
                 "V27", "V27e", "X80", "X80 Pro", "iQOO 11", "iQOO 11 Pro", "NEX 5"],
        "Samsung": ["SM-G998B", "SM-A325F", "SM-J415FN", "SM-A715F", "SM-A536B", "SM-A235F", "SM-G780F", "SM-A725F", "SM-G991B", "SM-F926B",
                    "S25", "S25+", "S25 Ultra", "A74", "A54", "A34", "Z Fold7", "Z Flip7", "M54", "F17"],
        "Xiaomi": ["2201117TG", "M2006C3LG", "22041219PG", "M2101K6G", "Redmi Note 10", "Mi 11 Lite", "Redmi 9T", "Poco X3 Pro", "Redmi 12C", "Mi 12X",
                   "Redmi Note 13", "Note 13 Pro", "Poco X5", "Poco X5 Pro", "Mi MIX 5", "Mi MIX 4"],
        "Oppo": ["CPH2349", "CPH1937", "CPH2185", "CPH2273", "F19 Pro", "A74", "Reno6", "A57", "Reno8", "A17",
                 "Find X8", "Find X8 Pro", "Reno9", "Reno9 Pro", "F31 Pro", "A98"],
        "Realme": ["RMX3620", "RMX1941", "RMX3085", "RMX2193", "C35", "Narzo 50A", "GT Neo 3", "8i", "9i", "X7 Max",
                   "GT 7", "GT 7 Pro", "Narzo 60", "Narzo 60 Pro", "C55", "Note 14"],
        "Infinix": ["X6833B", "X688C", "X6716", "X6815", "Hot 12", "Note 12", "Zero 5G", "Smart 6", "Hot 11S", "Note 11 Pro",
                    "Zero 40", "Zero 40 5G", "Hot 20", "Hot 20 Pro", "Note 12 Pro", "GT 30"],
        "Tecno": ["BD4h", "KG5j", "CH9n", "KF6n", "Spark 9", "Camon 19", "Phantom X", "Pouvoir 4", "Spark 10", "Camon 18P",
                  "Camon 20", "Camon 20 Pro", "Pova 5", "Pova 5 Pro", "Spark 10 Pro", "Pop 7"]
    }

    brand = random.choice(list(brands.keys()))
    model = random.choice(brands[brand])

    android_version = random.choice(["9", "10", "11", "12", "13", "14"])
    fbav = f"{random.randint(520,540)}.{random.randint(0,2)}.{random.randint(0,99)}.{random.randint(50,150)}"
    fbbv = random.randint(460000000, 480000000)

    density = random.choice([2.0, 2.5, 2.8, 3.0, 3.2, 3.5, 4.0])
    width = random.choice([720, 1080, 1440])
    height = random.choice([1520, 1600, 2340, 2400, 2460])

    # PH locale only
    locale = random.choice(["en_PH", "tl_PH"])

    # Fake but realistic IDs
    device_id = random_string(16)
    android_id = random_string(16)

    ua = (
        f"[FBAN/FB4A;"
        f"FBAV/{fbav};"
        f"FBBV/{fbbv};"
        f"FBDM/{{density={density},width={width},height={height}}};"
        f"FBLC/{locale};"
        f"FBMF/{brand};"
        f"FBBD/{brand};"
        f"FBPN/com.facebook.katana;"
        f"FBDV/{model};"
        f"FBSV/Android {android_version};"
        f"FBOP/1;"
        f"FBCA/arm64-v8a;"
        f"DEVICE-ID/{device_id};"
        f"ANDROID-ID/{android_id}]"
    )
    return ua

def user_agint():
   
    fbcr_values = [
        "AT&T", "Orange France", "Telia Sweden","Vodafone Italy", "Sky Mobile","Proximus Belgium", "Movistar Spain", "Tele2 Netherlands", "Vodafone Spain", "Telekom Deutschland","Eir Ireland", "KPN Netherlands", "Three Ireland", "Telekom Austria", "Telia Sweden","Vodafone Italy", "Sky Mobile", "Proximus Belgium", "Movistar Spain", "Tele2 Netherlands","Vodafone Spain", "Telekom Deutschland", "Eir Ireland", "KPN Netherlands", "Three Ireland","Telekom Austria", "Telia Sweden", "Vodafone Italy", "Sky Mobile", "Proximus Belgium","Movistar Spain", "Tele2 Netherlands","Vodafone Spain", "Telekom Deutschland", "Eir Ireland","KPN Netherlands", "Three Ireland", "Telekom Austria", "China Mobile", "NTT Docomo", "KT Corporation", "Singtel","AIS Thailand", "Viettel", "Smart Communications", "PTCL Pakistan", "Grameenphone Bangladesh","Nepal Telecom", "MTN Nigeria", "T-Mobile USA", "Verizon Wireless", "Rogers Canada","O2 United Kingdom", "Telstra Australia", "TIM Brazil", "Vivo India", "Telenor Norway","Mobilink Pakistan", "Bell Canada", "Etisalat UAE", "Claro Mexico", "Orange Spain","Vodafone Portugal", "Telkomsel Indonesia","Beeline Russia", "MTS Russia", "Optus Australia","SK Telecom South Korea", "Entel Chile", "MTNL India", "Tigo Ghana", "Idea India","DTAC Thailand", "Zong Pakistan", "Orange Romania", "EE United Kingdom", "Digi Malaysia","Koodo Canada", "Yoigo Spain", "Airtel Nigeria", "Airtel Kenya", "Telekom Malaysia","Cosmote Greece", "Digicel Jamaica", "LIME Caribbean", "Telus Canada", "Sprint USA","Movistar Mexico", "Vodafone Germany", "Optus Australia","Vivo Brazil", "Singtel Singapore", "Airtel India", "Ncell Nepal", "Telenor Sweden","MEO Portugal", "Claro Argentina", "EE Estonia", "Telkom South Africa", "Telenor Norway","Yoigo Spain", "Giffgaff United Kingdom", "Lycamobile France", "A1 Telekom Austria", "Telenor Hungary","Vodafone Greece", "Cosmote Romania", "Telenor Serbia", "Vodafone New Zealand", "Telekom Croatia","Orange Belgium", "Telkomsel Indonesia", "Vivacom Bulgaria", "Orange Poland", "Rogers Canada","Telkom South Africa", "Lycamobile Germany", "M1 Singapore", "DT Mobile Austria", "Claro Colombia","Telkomsel Indonesia", "Tele2 Norway", "Telia Estonia", "Telenor Denmark","Rakuten Mobile Japan","Ooredoo Qatar","Movistar Argentina", "T-Mobile Netherlands", "Telekom Hungary", "Vodafone Romania","NOS Portugal", "Digicel Haiti", "Three Hong Kong", "Airtel Bangladesh", "Telcel Mexico","Orange Moldova", "Telkomsel Indonesia", "Telenor Bulgaria","Vodafone Ukraine", "Cosmote Greece","T-Mobile Czech Republic", "NetOne Zimbabwe", "Glo Nigeria", "MTS Belarus", "Cell C South Africa","Maxis Malaysia", "Fido Canada", "Zain Saudi Arabia", "Telenor Serbia", "Beeline Uzbekistan","A1 Telekom Austria", "Zong Pakistan", "Jazz Pakistan", "Vodafone Portugal", "Telstra Australia","Vodafone Ireland", "Orange Slovakia", "Claro Peru", "Vivo Brazil", "Vodafone Czech Republic","Telenor Montenegro", "Digi Malaysia", "Etisalat Egypt", "Tigo Rwanda", "Robi Bangladesh","MTC Namibia", "AIS Thailand", "Vodafone Greece", "Orange Romania", "T-Mobile Poland","Telenor Hungary", "Telia Latvia", "Ooredoo Oman", "Optus Australia", "Orange Belgium","Telenor Norway", "Lycamobile France", "EE Estonia", "Yoigo Spain", "Giffgaff United Kingdom","Sprint USA", "Telus Canada", "Vodafone Germany", "Movistar Mexico", "Telkomsel Indonesia","Vivo India", "Airtel India", "Ncell Nepal", "Telenor Sweden", "MEO Portugal","Claro Argentina", "Telekom Croatia", "Cosmote Romania", "Orange Poland", "Telenor Serbia","Vodafone New Zealand", "Vivacom Bulgaria", "Telenor Denmark", "T-Mobile Netherlands", "NOS Portugal","Telkomsel Indonesia", "Tele2 Norway", "Telia Estonia", "Telenor Denmark", "Rakuten Mobile Japan","Ooredoo Qatar", "Movistar Argentina", "T-Mobile Netherlands", "Telekom Hungary", "Vodafone Romania","Digicel Haiti", "Three Hong Kong", "Airtel Bangladesh", "Telcel Mexico", "Orange Moldova","Telkomsel Indonesia", "O2 Germany", "Airtel Nigeria", "Orange Kenya","Digicel Jamaica","Unitel Angola", "MobiFone Vietnam", "TMN Portugal", "Grameenphone Bangladesh", "Movitel Mozambique","Telkom South Africa", "Globacom Nigeria", "Nawras Oman", "Vodafone Ghana", "Telenor Pakistan","Yoigo Spain", "SFR France", "Tigo Colombia", "Vodafone Qatar", "Etisalat UAE","Telenor Norway", "Telia Finland", "LIME Caribbean", "EE United Kingdom", "Koodo Canada","TIM Italy", "Telekom Romania", "Jio India", "Ooredoo Kuwait", "Orange Switzerland","Bouygues Telecom France", "Entel Bolivia", "A1 Telekom Austria", "MTN South Africa", "Vodafone Hungary","Zain Jordan", "Ncell Nepal", "Zain Kuwait", "Djezzy Algeria", "Smart Philippines","Telenor Bulgaria", "Cosmote Greece", "Vodafone Portugal", "Telstra Australia", "Three Ireland","Rogers Canada", "Safaricom Kenya", "Orange Luxembourg", "Elisa Finland", "Vodafone Netherlands","KPN Netherlands", "Telia Lithuania", "Vodafone Iceland", "Tigo Ghana", "Idea India","Tata Docomo India", "Aircel India", "Claro Chile", "Movistar Peru", "T-Mobile Croatia","Telkomsel Indonesia", "O2 Czech Republic", "Smartfren Indonesia", "Axiata Malaysia", "Digicel Caribbean","Beeline Kazakhstan", "Moldcell Moldova", "Djezzy Algeria", "Tigo Rwanda", "Vodafone Egypt","COSMOTE Cyprus", "Bell Mobility Canada", "Telenor Sweden", "3 Sweden", "DNA Finland","Zain Bahrain", "Ooredoo Tunisia", "Orange Morocco", "Vivacom Bulgaria", "VIPnet Croatia","Vodafone Greece", "Orange Romania", "T-Mobile Poland", "Telenor Hungary", "AIS Thailand","TrueMove Thailand", "Vodafone Czech Republic", "Digi Malaysia", "XL Axiata Indonesia", "Dialog Sri Lanka","MTN Uganda", "Airtel Bangladesh", "Viva Kuwait", "Wind Italy", "LMT Latvia","Yoigo Spain", "Maroc Telecom Morocco", "Orange Ivory Coast", "Airtel Malawi", "Airtel Zambia", "DITO", "Globe", "GOMO", "TNT", "TM"]
   
    fbmf_fbdv_dict = {

    "asus": ["ZenFone 8", "ROG Phone 5", "ZenFone 7", "ROG Phone 3", "ZenFone 6", "ROG Phone II", "ZenFone 5Z", "ZenFone 5", "ZenFone 4 Pro", "ZenFone 4", "ZenFone 3 Deluxe", "ZenFone 3", "ZenFone 2 Laser", "ZenFone 2", "ZenFone", "ZenFone Max Pro (M2)", "ZenFone Max Pro (M1)", "ZenFone 6Z", "ZenFone Max Plus (M2)", "ZenFone Max (M2)", "ZenFone Max (M1)", "ZenFone Live", "ZenFone Zoom", "ZenFone Selfie", "ASUS_Z01RD", "ASUS_Z01QD", "ASUS_I01WD", "ASUS_I01BD", "ASUS_I01HDA", "Zenfone 12 Ultra", "ROG Phone 9 Pro", "ROG Phone 9 FE", "ROG Phone 9", "Zenfone 11 Ultra", "ROG Phone 8 Pro", "ROG Phone 8", "Zenfone 10", "ROG Phone 7 Ultimate", "ROG Phone 7", "ROG Phone 6D Ultimate", "ROG Phone 6D", "ROG Phone 6 Diablo Immortal Edition", "ROG Phone 6 Batman Edition", "Zenfone 9", "ROG Phone 6 Pro", "ROG Phone 6", "ROG Phone 5s Pro", "ROG Phone 5s", "Smartphone for Snapdragon Insiders"],
    "lenovo": ["Legion Phone Duel 2", "Legion Phone Duel", "K12 Note", "K10 Note", "Z6 Pro", "Z5 Pro", "Lenovo Z6 Pro", "Lenovo Z6 Youth", "Lenovo Z5s", "Lenovo Z5 Pro GT", "Lenovo Z5 Pro", "Lenovo Z5", "Lenovo K9", "Lenovo A5", "Lenovo K320t", "Lenovo K8 Note", "Lenovo K6 Note", "Lenovo Vibe K5 Note", "Lenovo Vibe K5", "Lenovo Vibe P1", "Lenovo Vibe X3", "Lenovo Vibe Z2 Pro", "Lenovo Vibe Z2", "Lenovo Vibe Z","A6000", "A6000 Plus", "A7000", "A7000 Turbo", "A2010", "A2010-a", "K3 Note", "Vibe K4 Note", "Vibe K5 Note", "Vibe K5 Plus", "Vibe K5", "Vibe K5 Lite", "Vibe K5 Power", "Vibe K5 S", "Vibe X2", "Vibe X3", "Vibe Z2 Pro", "K6 Power", "K6 Note", "K6", "K6 Plus", "K6 Turbo", "Vibe C", "Vibe C2", "Vibe C2 Power", "Vibe C2 K10a40", "Vibe C2 K10a40C", "Vibe B", "Vibe B A2016a40", "Vibe B A2016b30", "Vibe B A2016b31", "Vibe B A2016b31C", "Vibe B A2016b30A", "Vibe B A2016b30B", "Vibe B A2016b30C", "Vibe B A2016b30D", "Vibe B A2016b30E", "Vibe B A2016b30G", "Vibe B A2016b30J", "Vibe B A2016b30K", "Vibe B A2016b30L", "Vibe B A2016b30M", "Vibe B A2016b30N", "Vibe B A2016b30O", "Vibe B A2016b30Q", "Vibe B A2016b30R", "Vibe B A2016b30T", "Vibe B A2016b30W", "Vibe B A2016b30Y", "Vibe B A2016b31A", "Vibe B A2016b31B", "Vibe B A2016b31C", "Vibe B A2016b31E", "Vibe B A2016b31F", "Vibe B A2016b31G", "Vibe B A2016b31H", "Vibe B A2016b31K", "Vibe B A2016b31L", "Vibe B A2016b31M", "Vibe B A2016b31N", "Vibe B A2016b31O", "Vibe B A2016b31P", "Vibe B A2016b31Q", "Vibe B A2016b31R", "Vibe B A2016b31S", "Vibe B A2016b31T", "Vibe B A2016b31U", "Vibe B A2016b31V", "Vibe B A2016b31W", "Vibe B A2016b31X", "Vibe B A2016b31Y", "Vibe B A2016b31Z", "Vibe B A2016b31AA", "Vibe B A2016b31AB", "Vibe B A2016b31AC", "Vibe B A2016b31AD", "Vibe B A2016b31AE", "Vibe B A2016b31AF", "Vibe B A2016b31AG", "Vibe B A2016b31AH", "Vibe B A2016b31AI", "Vibe B A2016b31AJ", "Vibe B A2016b31AK", "Vibe B A2016b31AL", "Vibe B A2016b31AM", "Vibe B A2016b31AN", "Vibe B A2016b31AO", "Vibe B A2016b31AP", "Vibe B A2016b31AQ", "Vibe B A2016b31AR", "Vibe B A2016b31AS", "Vibe B A2016b31AT", "Vibe B A2016b31AU", "Vibe B A2016b31AV", "Vibe B A2016b31AW", "Vibe B A2016b31AX", "Vibe B A2016b31AY", "Vibe B A2016b31AZ", "Vibe B A2016b31BA", "Vibe B A2016b31BB", "Vibe B A2016b31BC", "Vibe B A2016b31BD", "Vibe B A2016b31BE", "Vibe B A2016b31BF", "Vibe B A2016b31BG", "Vibe B A2016b31BH", "Vibe B A2016b31BI", "Vibe B A2016b31BJ", "Vibe B A2016b31BK", "Vibe B A2016b31BL", "Vibe B A2016b31BM", "Vibe B A2016b31BN", "Vibe B A2016b31BO", "Vibe B A2016b31BP", "Vibe B A2016b31BQ", "Vibe B A2016b31BR", "Vibe B A2016b31BS"],
    "sony": ["Xperia 5 III", "Xperia 10 II", "Xperia 1 II", "Xperia 10 Plus", "Xperia 1", "Xperia XZ3", "Xperia 1 III", "Xperia 1 II", "Xperia 1", "Xperia 5 III", "Xperia 5 II", "Xperia 5", "Xperia 10 III", "Xperia 10 II", "Xperia 10", "Xperia Pro", "Xperia L4", "Xperia L3", "Xperia XZ3", "Xperia XZ2 Premium", "Xperia XZ2", "Xperia XZ1 Compact", "Xperia XZ1", "Xperia XZ Premium", "Xperia XZ", "Xperia XA2 Ultra", "Xperia XA2", "Xperia XA1 Ultra", "Xperia XA1 Plus", "Xperia XA1", "Xperia X Compact","C6603", "D6503", "F5121", "F8331", "G3116", "H3113", "J9210", "XQ-AS52", "XQ-AD52", "XQ-BT52", "XQ-BS52", "XQ-AT51", "XQ-AT52", "XQ-AD52", "XQ-AT52", "XQ-AT42", "XQ-AT41", "XQ-AD51", "XQ-BT51", "XQ-BS41", "XQ-BS52", "XQ-BT52", "XQ-AD51", "XQ-BT51", "XQ-BS41", "XQ-AT41", "XQ-BS52", "XQ-BT52", "XQ-AS42", "XQ-BS42", "XQ-AT42", "XQ-BS41", "XQ-AT51", "XQ-AD51", "XQ-AD42", "XQ-AS41", "XQ-BT41", "XQ-BT51", "XQ-BS51", "XQ-BS42", "XQ-AS52", "XQ-AS41", "XQ-BS42", "XQ-BT41", "XQ-AS42", "XQ-AT42", "XQ-AD42", "XQ-BS41", "XQ-AT41", "XQ-BS51", "XQ-BT51", "XQ-AT51", "XQ-AD51", "F8131", "F8132", "G3121", "G3112", "G3123", "G3125", "G8141", "G8142", "G8341", "G8342", "H8216", "H8266", "H8296", "H8416", "H9436", "H9461", "H9436", "H9461", "H9436", "H9493", "H8541", "H8526", "H8116", "H8166", "I4213", "I4293", "I4293", "I4312", "I4332", "I4332", "I4113", "I4193", "I4213", "I4312", "I4332", "I4293", "I4293", "I4213", "I4312", "I4332", "I4312", "I4332", "I4293", "I4293", "I4213", "I4312", "I4332", "I4293", "I4293", "I4213", "I4312", "I4332", "I4312", "I4332", "I4293", "I4293", "I4213", "I4312", "I4332", "I4293", "I4293", "I4213", "I4312", "I4332", "I4312", "I4332", "I4293", "I4293", "I4213", "I4312", "I4332", "I4293", "I4293", "I4213", "I4312", "I4332", "I4312", "I4332", "I4293", "I4293", "I4213", "I4312", "I4332", "I4293", "I4293", "I4213"],
    "htc": ["Wildfire E3", "Desire 21 Pro", "U20 5G", "Desire 20 Pro", "Desire 19+", "U12 Life","HTC U20", "HTC U12+", "HTC U11", "HTC U12+", "HTC U12 Life", "HTC U11+", "HTC U11 Life", "HTC U11", "HTC U Ultra", "HTC 10", "HTC One M9", "HTC One M8", "HTC One (M7)", "HTC Desire 820", "HTC Desire 816", "HTC Desire 610", "HTC Desire 510", "HTC Butterfly S", "HTC One Max", "HTC One Mini", "HTC Desire 600", "HTC First", "HTC One X+","HTC One M8", "HTC One M9", "HTC 10", "HTC U11", "HTC U12+", "HTC U Ultra", "HTC U Play", "HTC Desire 626", "HTC Desire 816", "HTC Desire 610", "HTC Desire 510", "HTC Desire 820", "HTC Desire 626G+", "HTC One X", "HTC One X+", "HTC One S", "HTC One V", "HTC One Mini", "HTC One Mini 2", "HTC One Max", "HTC One E8", "HTC One E9", "HTC One A9", "HTC One E9+", "HTC One M8s", "HTC Desire Eye", "HTC Desire 820s", "HTC Desire 816G", "HTC Desire 626s", "HTC Desire 530", "HTC Desire 828", "HTC 10 Lifestyle", "HTC U11 Life", "HTC U11 Eyes", "HTC U11+"],
    "apple": ["iPhone 13 Pro", "iPhone 13", "iPhone 13 mini", "iPhone 12 Pro", "iPhone 12", "iPhone SE (3rd Gen)", "iPhone 13 Pro Max", "iPhone 13 Pro", "iPhone 13", "iPhone 13 mini", "iPhone 12 Pro Max", "iPhone 12 Pro", "iPhone 12", "iPhone 12 mini", "iPhone SE (2nd generation)", "iPhone 11 Pro Max", "iPhone 11 Pro", "iPhone 11", "iPhone XR", "iPhone XS Max", "iPhone XS", "iPhone X", "iPhone 8 Plus", "iPhone 8", "iPhone 7 Plus", "iPhone 7", "iPhone SE (1st generation)", "iPhone 6s Plus", "iPhone 6s", "iPhone 6 Plus", "iPhone 6", "iPhone 5s", "iPhone 5c", "iPhone 5", "iPhone 4s", "iPhone 4", "iPhone 3GS", "iPhone 3G", "iPhone","A1549", "A1522", "A1586", "A1633", "A1688", "A1699", "A1700", "A1660", "A1778", "A1661", "A1784", "A1863", "A1901", "A1865", "A1902", "A1920", "A1921", "A2101", "A2102", "A2104", "A1984", "A2103", "A1920", "A1921", "A2160", "A2161", "A2215", "A2217", "A2218", "A2220", "A2221", "A2223", "A2111", "A2229", "A2112", "A2131", "A2106", "A2107", "A2108", "A2162", "A2047", "A2048", "A2049", "A2105", "A2014", "A2015", "A2016", "A1867", "A1868", "A1897", "A1898", "A1899", "A1900", "A1903", "A1923", "A2212", "A2200", "A2202", "A2201", "A2301", "A2223", "A2215", "A1866", "A1993", "A1990", "A2013", "A2012", "A1983", "A1954", "A1953", "A2100", "A2005", "A2114", "A2116", "A2110", "A1920", "A1921", "A1985", "A2115", "A2117", "A2118", "A2003", "A2004", "A2160", "A2161", "A2202", "A2298", "A2299", "A2162", "A2270", "A2271", "A2229", "A2272", "A2273", "A2301", "A2304", "A2324", "A2325", "A2340", "A2341", "A2342", "A2375", "A2376", "A2377", "A2378", "A2406", "A2407", "A2408", "A2451", "A2452", "A2453", "A2600", "A2594", "A2503", "A2571", "A2570", "A2410", "A2402", "A2412", "A2399", "A2400", "A2466", "A2478", "A2479", "A2480", "A2522", "A2523", "A2524", "A2602", "A2604", "A2610", "A2612", "A2626", "A2628", "A2633", "A2634", "A2616", "A2617", "A2630", "A2631", "A2632", "A2624", "A2649", "A2646", "A2647", "A2653", "A2656", "A2654", "A2655", "A2657", "A2658", "A2398", "A2399", "A2403", "A2404", "A2405", "A2406", "A2399", "A2407", "A2408", "A2400", "A2466", "A2478", "A2479", "A2480", "A2522", "A2523", "A2524", "A2602", "A2604", "A2610", "A2612", "A2626", "A2628", "A2633", "A2634", "A2616", "A2617", "A2630", "A2631", "A2632", "A2624", "A2649", "A2646", "A2647", "A2653", "A2656", "A2654", "A2655", "A2657", "A2658", "A2398", "A2399", "A2403", "A2404", "A2405", "A2406", "A2399", "A2407", "A2408", "A2400", "A2466", "A2478", "A2479", "A2480", "A2522", "A2523", "A2524", "A2602", "A2604", "A2610", "A2612", "A2626", "A2628", "A2633", "A2634", "A2616", "A2617", "A2630", "A2631", "A2632", "A2624", "A2649", "A2646", "A2647", "A2653", "A2656", "A2654", "A2655", "A2657", "A2658", "A2398", "A2399", "A2403", "A2404", "A2405", "A2406", "A2399", "A2407", "A2408", "A2400", "A2466", "A2478", "A2479", "A2480", "A2522", "A2523", "A2524", "A2602", "A2604", "A2610", "A2612", "A2626", "A2628", "A2633", "A2634", "A2616", "A2617", "A2630", "A2631", "A2632", "A2624", "A2649", "A2646", "A2647", "A2653", "A2656", "A2654", "A2655", "A2657", "A2658", "A2398", "A2399", "A2403", "A2404", "A2405", "A2406", "A2399", "A2407", "A2408", "A2400", "A2466", "A2478", "A2479", "A2480", "A2522", "A2523", "A2524", "A2602"],
    "oppo": ["Reno 7 Pro", "Reno 7", "Reno 6 Pro+", "A95", "A96", "A93", "Oppo Find X3 Pro", "Oppo Find X2 Pro", "Oppo Find X2", "Oppo Reno 6 Pro+", "Oppo Reno 6 Pro", "Oppo Reno 6", "Oppo Reno 5 Pro+", "Oppo Reno 5 Pro", "Oppo Reno 5", "Oppo A94", "Oppo A74", "Oppo F19 Pro+", "Oppo F19 Pro", "Oppo F19", "Oppo A93", "Oppo A53", "Oppo A33", "Oppo A32", "Oppo A72", "Oppo A52", "Oppo A92", "Oppo A12", "Oppo Reno 3 Pro", "Oppo Reno 3", "Oppo Reno 2", "Oppo Reno", "Oppo K7x", "Oppo K7", "Oppo A9 (2020)", "Oppo A5 (2020)", "CPH1903", "CPH1803", "CPH1859", "CPH1969", "CPH1989", "CPH1919", "CPH1941", "CPH1983", "CPH1963", "CPH1879", "CPH1831", "CPH2035", "CPH2069", "CPH1987", "CPH2071", "CPH2083", "CPH2015", "CPH2019", "CPH2173", "CPH2089", "CPH2067", "CPH2017", "CPH2087", "CPH2205", "CPH2251", "CPH2197", "CPH2235", "CPH2347", "CPH2295", "CPH2249", "CPH2243", "CPH2349", "CPH2359", "CPH2383", "CPH2381", "CPH2239", "CPH2213", "CPH2129", "CPH2195", "CPH2227", "CPH2316", "CPH2353", "CPH2261", "CPH2225", "CPH2269", "CPH2073", "CPH2185", "CPH1877", "CPH2013", "CPH2061", "CPH1955", "CPH1871", "CPH1801", "CPH1873", "CPH1901", "CPH1809", "CPH1853", "CPH1923", "CPH1981", "CPH1833", "CPH1917", "CPH1967", "CPH1937", "CPH1893", "CPH1931", "CPH1921", "CPH1823", "CPH2023", "CPH2021", "CPH2103", "CPH2220", "CPH2127", "CPH2059", "CPH2139", "CPH2253", "CPH2267", "CPH2263", "CPH2247", "CPH2241", "CPH2297", "CPH2357", "CPH2255", "CPH2345", "CPH2329", "CPH2209", "CPH2191", "CPH2199", "CPH2289", "CPH2319", "CPH2343", "CPH2363", "CPH2161", "CPH2163", "CPH1979", "CPH1977", "CPH1973", "CPH1965", "CPH1959", "CPH1951", "CPH1913", "CPH1909", "CPH1905", "CPH1861", "CPH1863", "CPH1967", "CPH1933", "CPH1937", "CPH1921", "CPH1923", "CPH1987", "CPH1919", "CPH1897", "CPH1875", "CPH1874", "CPH1872", "CPH1865", "CPH1863", "CPH1862", "CPH1853", "CPH1852", "CPH1851", "CPH1843", "CPH1841", "CPH1835", "CPH1833", "CPH1832", "CPH1831", "CPH1825", "CPH1823", "CPH1821", "CPH1819", "CPH1813", "CPH1812", "CPH1811", "CPH1809", "CPH1808", "CPH1807", "CPH1805", "CPH1803", "CPH1801"],
    "realme": ["Realme GT Master Edition", "Realme 8i", "Realme 8s", "Narzo 30", "Narzo 20", "Realme 7i", "Realme 8", "Realme 7 Pro", "Realme X50 Pro","Realme GT Master Explorer Edition", "Realme GT Master Edition", "Realme GT", "Realme 8 Pro", "Realme 8", "Realme Narzo 30 Pro", "Realme Narzo 30A", "Realme X7 Pro", "Realme X7", "Realme 7 Pro", "Realme 7", "Realme C21", "Realme C20", "Realme C15", "Realme C12", "Realme C11", "Realme 6 Pro", "Realme 6", "Realme X2 Pro", "Realme XT", "Realme 5 Pro", "Realme 5", "Realme 3 Pro", "Realme 3", "Realme 2 Pro", "Realme 2", "Realme 1","RMX2111", "RMX3092", "RMX3161", "RMX3142", "RMX3185", "RMX3186", "RMX3281", "RMX3274", "RMX3361", "RMX3165", "RMX3243", "RMX3242", "RMX3294", "RMX3162", "RMX3241", "RMX3290", "RMX3289", "RMX3270", "RMX3267", "RMX3266", "RMX3263", "RMX3260", "RMX3240", "RMX3280", "RMX3276", "RMX3244", "RMX3121", "RMX3063", "RMX3061", "RMX3090", "RMX3091", "RMX3080", "RMX3211", "RMX3334", "RMX3221", "RMX3295", "RMX3292", "RMX3331", "RMX3383", "RMX3350", "RMX3332", "RMX3300", "RMX3310", "RMX3311", "RMX3385", "RMX3336", "RMX3337", "RMX3338", "RMX3235", "RMX3225", "RMX3124", "RMX3065", "RMX3143", "RMX3201", "RMX3070", "RMX3250", "RMX3246", "RMX3261", "RMX3071", "RMX3150", "RMX3164", "RMX3141", "RMX3063", "RMX3060", "RMX3357", "RMX3223", "RMX3330", "RMX3284", "RMX3362", "RMX3236", "RMX3193", "RMX3191", "RMX3358", "RMX3384", "RMX3262", "RMX3248", "RMX3339", "RMX3283", "RMX3195", "RMX3093", "RMX3098", "RMX3245", "RMX3095", "RMX3064", "RMX3341", "RMX3340", "RMX3365", "RMX3363", "RMX3364", "RMX3366", "RMX3367", "RMX3368", "RMX3369", "RMX3370", "RMX3371", "RMX3372", "RMX3373", "RMX3374", "RMX3375", "RMX3376", "RMX3377", "RMX3378", "RMX3379", "RMX3380", "RMX3381", "RMX3382", "RMX3312", "RMX3249", "RMX3094", "RMX3116", "RMX3187", "RMX3096", "RMX3097", "RMX3171", "RMX3152", "RMX3115", "RMX3081", "RMX3272", "RMX3273", "RMX3264", "RMX3265", "RMX3269", "RMX3268", "RMX3082", "RMX3083", "RMX3084", "RMX3085", "RMX3086", "RMX3087", "RMX3088", "RMX3089", "RMX3099", "RMX309A", "RMX309B", "RMX309C", "RMX309D", "RMX309E", "RMX309F", "RMX309G", "RMX309H", "RMX309I", "RMX309J", "RMX309K", "RMX309L", "RMX309M", "RMX309N", "RMX309O", "RMX309P", "RMX309Q", "RMX309R", "RMX309S", "RMX309T", "RMX309U", "RMX309V", "RMX309W", "RMX309X", "RMX309Y", "RMX309Z", "RMX31ZM", "RMX31ZN", "RMX31ZS", "RMX31ZT", "RMX31ZW", "RMX31ZV", "RMX31ZR", "RMX31ZQ", "RMX31ZP", "RMX31ZO", "RMX31ZN", "RMX31ZM", "RMX31ZL", "RMX31ZK", "RMX31ZJ", "RMX31ZI", "RMX31ZH", "RMX31ZG", "RMX31ZF", "RMX31ZE", "RMX31ZD", "RMX31ZC"],
    "motorola": ["Moto G100", "Moto G60", "Moto G40 Fusion", "Moto G30", "Moto G9 Power", "Moto G8", "Moto G Power 2022", "Moto G7", "Moto G Stylus 2022", "Motorola Edge 20 Pro", "Motorola Edge 20", "Motorola Edge 20 Lite", "Motorola Moto G Stylus (2021)", "Motorola Moto G Power (2021)", "Motorola Moto G Play (2021)", "Motorola Moto G9 Plus", "Motorola Moto G9", "Motorola Moto G8 Plus", "Motorola Moto G8 Power", "Motorola Moto G8", "Motorola Moto G7 Plus", "Motorola Moto G7 Power", "Motorola Moto G7 Play", "Motorola Moto G7", "Motorola Moto G6 Plus", "Motorola Moto G6", "Motorola Moto G5S Plus", "Motorola Moto G5 Plus", "Motorola Moto G5", "Motorola Moto G4 Plus", "Motorola Moto G4", "Motorola Moto X4", "Motorola Moto X (2nd Gen)", "Motorola Moto X", "Motorola Moto Z3 Play", "Motorola Moto Z2 Play", "Motorola Moto Z", "Motorola Moto E7 Plus", "Motorola Moto E6 Plus", "Motorola Moto E5 Plus", "Motorola Moto E4 Plus", "Motorola Moto E (2nd Gen)", "Motorola Moto E", "XT2127-2", "XT2127-4", "XT2127-5", "XT2127-6", "XT2127-7", "XT2127-8", "XT2127-10", "XT2127-11", "XT2127-12", "XT2127-13", "XT2127-14", "XT2127-15", "XT2127-16", "XT2127-17", "XT2127-18", "XT2127-19", "XT2127-20", "XT2127-21", "XT2127-22", "XT2127-23", "XT2127-24", "XT2127-25", "XT2127-26", "XT2127-27", "XT2127-28", "XT2127-29", "XT2127-30", "XT2127-31", "XT2127-32", "XT2127-33", "XT2127-34", "XT2127-35", "XT2127-36", "XT2127-37", "XT2127-38", "XT2127-39", "XT2127-40", "XT2127-41", "XT2127-42", "XT2127-43", "XT2127-44", "XT2127-45", "XT2127-46", "XT2127-47", "XT2127-48", "XT2127-49", "XT2127-50", "XT2127-51", "XT2127-52", "XT2127-53", "XT2127-54", "XT2127-55", "XT2127-56", "XT2127-57", "XT2127-58", "XT2127-59", "XT2127-60", "XT2127-61", "XT2127-62", "XT2127-63", "XT2127-64", "XT2127-65", "XT2127-66", "XT2127-67", "XT2127-68", "XT2127-69", "XT2127-70", "XT2127-71", "XT2127-72", "XT2127-73", "XT2127-74", "XT2127-75", "XT2127-76", "XT2127-77", "XT2127-78", "XT2127-79", "XT2127-80", "XT2127-81", "XT2127-82", "XT2127-83", "XT2127-84", "XT2127-85", "XT2127-86", "XT2127-87", "XT2127-88", "XT2127-89", "XT2127-90", "XT2127-91", "XT2127-92", "XT2127-93", "XT2127-94", "XT2127-95", "XT2127-96", "XT2127-97", "XT2127-98", "XT2127-99", "XT2127-100", "XT2127-101", "XT2127-102", "XT2127-103", "XT2127-104", "XT2127-105", "XT2127-106", "XT2127-107", "XT2127-108", "XT2127-109", "XT2127-110", "XT2127-111", "XT2127-112", "XT2127-113", "XT2127-114", "XT2127-115", "XT2127-116", "XT2127-117", "XT2127-118", "XT2127-119", "XT2127-120", "XT2127-121", "XT2127-122", "XT2127-123", "XT2127-124", "XT2127-125", "XT2127-126", "XT2127-127", "XT2127-128", "XT2127-129", "XT2127-130", "XT2127-131", "XT2127-132", "XT2127-133", "XT2127-134", "XT2127-135", "XT2127-136", "XT2127-137", "XT2127-138", "XT2127-139", "XT2127-140", "XT2127-141", "XT2127-142", "XT2127-143", "XT2127-144", "XT2127-145", "XT2127-146", "XT2127-147", "XT2127-148", "XT2127-149", "XT2127-150", "XT2127-151", "XT2127-152", "XT2127-153"],
    "nokia": ["Nokia X20", "Nokia X10", "Nokia G20", "Nokia G10", "Nokia 8.3 5G", "Nokia 5.4", "Nokia 3.4", "Nokia 2.4", "Nokia 8.1", "Nokia 7.2", "Nokia 6.2", "Nokia 4.2", "Nokia 3.2", "Nokia 2.2", "Nokia 9 PureView", "Nokia 8 Sirocco", "Nokia 8", "Nokia 7 Plus", "Nokia 7.1", "Nokia 6.1 Plus", "Nokia 6.1", "Nokia 5.1 Plus", "Nokia 5.1", "Nokia 4.1", "Nokia 3.1 Plus", "Nokia 3.1", "Nokia 2.1", "Nokia 1", "TA-1337", "TA-1380", "TA-1395", "TA-1208", "TA-1208", "TA-1334", "TA-1336", "TA-1230", "TA-1239", "TA-1283", "TA-1335", "TA-1234", "TA-1347", "TA-1353", "TA-1340", "TA-1233", "TA-1338", "TA-1386", "TA-1307", "TA-1296", "TA-1281", "TA-1333", "TA-1244", "TA-1235", "TA-1357", "TA-1236", "TA-1339", "TA-1316", "TA-1329", "TA-1343", "TA-1354", "TA-1300", "TA-1303", "TA-1289", "TA-1315", "TA-1287", "TA-1342", "TA-1351", "TA-1331", "TA-1325", "TA-1295", "TA-1240", "TA-1286", "TA-1328", "TA-1284", "TA-1293", "TA-1341", "TA-1292", "TA-1327", "TA-1298", "TA-1323", "TA-1238", "TA-1291", "TA-1345", "TA-1309", "TA-1344", "TA-1324", "TA-1346", "TA-1326", "TA-1304", "TA-1320", "TA-1348", "TA-1318", "TA-1330", "TA-1280", "TA-1246", "TA-1248", "TA-1317", "TA-1299", "TA-1310", "TA-1350", "TA-1332", "TA-1242", "TA-1206", "TA-1294", "TA-1313", "TA-1249", "TA-1241", "TA-1216", "TA-1297", "TA-1285", "TA-1319", "TA-1243", "TA-1356"],
    "xiaomi": ["Mi 11", "Mi 10 Pro", "Mi 9T","M2101K7AG","M2003J15SC","M2004J19C","M2006C3LG","M2007J20CG","M2010J19CG","M2011K2C","M2012K11AG","M2101K7BG","M2101K9G","M2102J20SG","M2102K1G","M2012K11C","Redmi 6A","M2003J15SC","MI MAX 2","AT&amp;amp-T","Redmi Note 4","Redmi Note 5", "Redmi 4X","Redmi Note 8","Redmi Note 8 Pro","Xiaomi Mi 11 Ultra", "Xiaomi Mi 11 Pro", "Xiaomi Mi 11", "Xiaomi Mi 10 Ultra", "Xiaomi Mi 10 Pro", "Xiaomi Mi 10", "Xiaomi Mi 10T Pro", "Xiaomi Mi 10T", "Xiaomi Mi 9T Pro", "Xiaomi Mi 9T", "Xiaomi Mi 9 Pro 5G", "Xiaomi Mi 9", "Xiaomi Mi 8 Pro", "Xiaomi Mi 8", "Xiaomi Mi 8 Lite", "Xiaomi Mi 8 SE", "Xiaomi Mi Mix 3", "Xiaomi Mi Mix 2S", "Xiaomi Mi Mix 2", "Xiaomi Mi Mix", "Xiaomi Redmi Note 11 Pro+", "Xiaomi Redmi Note 11 Pro", "Xiaomi Redmi Note 11", "Xiaomi Redmi Note 10 Pro", "Xiaomi Redmi Note 10", "Xiaomi Redmi Note 9 Pro", "Xiaomi Redmi Note 9", "Xiaomi Redmi Note 8 Pro", "Xiaomi Redmi Note 8", "Xiaomi Redmi Note 7 Pro", "Xiaomi Redmi Note 7", "Xiaomi Redmi K40 Pro", "Xiaomi Redmi K40", "Xiaomi Redmi K30 Pro", "Xiaomi Redmi K30", "Xiaomi Redmi K20 Pro", "Xiaomi Redmi K20", "Xiaomi Poco X3 Pro", "Xiaomi Poco X3", "Xiaomi Poco X2", "Xiaomi Poco F3", "Xiaomi Poco F2 Pro", "Xiaomi Poco F1"],
    "samsung": ["Galaxy S21", "Galaxy A52", "Galaxy S20","SM-A500F","SM-A500FU","SM-A500H","SM-G532F","SM-G900F","SM-G920F","SM-G930F","SM-G935F","SM-G950F","SM-J320F","SM-J320FN","SM-J320H","SM-J320M","SM-J510FN","SM-J701F","SM-N920S","SM-T111","SM-T230","SM-T231","SM-T235","SM-T280","SM-T311","SM-T315","SM-T525","SM-T531","SM-T535","SM-T555","SM-T561","SM-T705","SM-T805","SM-T820","SPH-L720","SM-S906E", "Samsung Galaxy S21 Ultra", "Samsung Galaxy S21+", "Samsung Galaxy S21", "Samsung Galaxy Note 20 Ultra", "Samsung Galaxy Note 20", "Samsung Galaxy S20 Ultra", "Samsung Galaxy S20+", "Samsung Galaxy S20", "Samsung Galaxy Note 10+", "Samsung Galaxy Note 10", "Samsung Galaxy S10+", "Samsung Galaxy S10", "Samsung Galaxy Note 9", "Samsung Galaxy S9+", "Samsung Galaxy S9", "Samsung Galaxy Note 8", "Samsung Galaxy S8+", "Samsung Galaxy S8", "Samsung Galaxy Note 7", "Samsung Galaxy S7 Edge", "Samsung Galaxy S7", "Samsung Galaxy Note 5", "Samsung Galaxy S6 Edge+", "Samsung Galaxy S6 Edge", "Samsung Galaxy S6", "Samsung Galaxy Note 4", "Samsung Galaxy S5", "Samsung Galaxy S4", "Samsung Galaxy S3", "Samsung Galaxy Note 3", "SM-G991", "SM-G981", "SM-G973", "SM-G960", "SM-G950", "SM-G930", "SM-G920", "SM-G900", "GT-I9500", "GT-I9300", "GT-I9100", "GT-I9000", "SM-N981", "SM-N970", "SM-N960", "SM-N950", "SM-N920", "SM-N910", "SM-N900", "GT-N7100", "GT-N7000", "SM-G991", "SM-G981", "SM-G973", "SM-G960", "SM-G950", "SM-G930", "SM-G920", "SM-G900", "GT-I9500", "GT-I9300", "GT-I9100", "GT-I9000", "SM-N981", "SM-N970", "SM-N960", "SM-N950", "SM-N920", "SM-N910", "SM-N900", "GT-N7100", "GT-N7000", "SM-A526B", "SM-A516B", "SM-A516N", "SM-A526U", "SM-A716U", "SM-A716V", "SM-A5260", "SM-A526W", "SM-A126U", "SM-A126V", "SM-A016G", "SM-A016B", "SM-A016M", "SM-A025M", "SM-A025F", "SM-A217F", "SM-A217M", "SM-A207F", "SM-A207M", "SM-A102U", "SM-A102U1", "SM-A102W", "SM-A102N", "SM-A1020", "SM-A105F", "SM-A105G", "SM-A105M", "SM-A202F", "SM-A202G", "SM-A202M", "SM-A125U", "SM-A125V", "SM-A022G", "SM-A022M", "SM-A027G", "SM-A027M", "SM-A2170", "SM-A115M", "SM-A107M", "SM-A107F", "SM-A107M", "SM-A0220", "SM-A115F", "SM-A102F", "SM-A1050"],
    "vivo": ["Vivo_X60_Pro", "Vivo_X50_Pro", "Vivo_X30_Pro", "Vivo_X27", "Vivo_X23", "Vivo_X21", "Vivo_V21", "Vivo_V17", "Vivo_V15", "Vivo_V11", "Vivo_V9", "Vivo_Y95", "Vivo_Y91", "Vivo_Y81", "Vivo_Y71", "Vivo_S1", "V2056", "V2112A", "V2112", "V2122A", "V2120A", "V2120", "V2116A", "V2114A", "V2112A", "V2010A", "V2019A", "V2010", "V2003A", "V2002A", "V2002", "V1932A", "V1932T", "V1932", "V1929A", "V1928A", "V1928T", "V1928", "V1927A", "V1926A", "V1925A", "V1925", "V1924A", "V1922A", "V1921A", "V1921", "V1920A", "V1919A", "V1916A", "V1916", "V1912A", "V1911A", "V1910A", "V1910", "V1909A", "V1907A", "V1905", "V1903A", "V1901A", "V1901T", "V1901", "V1836", "V1824A", "V1824T", "V1824", "V1818A", "V1818T", "V1813A", "V1813T", "V1813", "V1812A", "V1811A", "V1811T", "V1811", "V1808A", "V1808T", "V1808", "V1801A", "V1801T", "V1801", "V1730T", "V1730F", "V1730A", "V1730", "V1724A", "V1723A", "V1723", "V1721A", "V1720A", "V1720T", "V1720", "V1716A", "V1715A", "V1715", "V1713A", "V1713", "V1712A", "V1712", "V1711T", "V1711A", "V1711", "V1709A", "V1709T", "V1709", "V1708A", "V1708T", "V1707A", "V1707T", "V1706T", "V1706", "V1703A", "V1701A", "V1701", "V1624A", "V1623A", "V1622A", "V1622", "V1621A", "V1619", "V1618A", "V1617A", "V1616", "V1615T", "V1614T", "V1613", "V1611T", "V1611", "V1608A", "V1609", "V1605", "V1604", "V1603", "V1601", "V1570", "V1562", "V1561", "V1550", "V1548", "V1546", "V1543", "V1542", "V1540", "V1530", "V1520", "V1510", "V1500", "V1420", "V1400", "V1310", "V1320"],
    "zte": ["ZTE_Axon_10_Pro", "ZTE_Axon_9", "ZTE_Axon_7", "ZTE_Axon_7_Mini", "ZTE_Blade_20", "ZTE_Blade_10", "ZTE_Blade_V10", "ZTE_Blade_V9", "ZTE_Blade_X", "ZTE_Blade_A7", "ZTE_Nubia_Red_Magic", "ZTE_Nubia_Z20", "ZTE_Nubia_X", "ZTE_Nubia_Z18", "ZTE_Nubia_Z17","Axon_10_Pro", "Axon_9", "Axon_7", "Axon_7_Mini", "Blade_20", "Blade_10", "Blade_V10", "Blade_V9", "Blade_X", "Blade_A7", "Nubia_Red_Magic", "Nubia_Z20", "Nubia_X", "Nubia_Z18", "Nubia_Z17"],
    "lg": ["LG_G8", "LG_V50", "LG_V40", "LG_G7", "LG_V30", "LG_G6", "LG_V20", "LG_G5", "LG_V10", "LG_G4", "LG_G3", "LG_G2", "LG_G_Flex"],
    "huawei": ["Huawei_P40", "Huawei_P30", "Huawei_P20", "Huawei_Mate_30", "Huawei_Mate_20", "Huawei_Mate_10", "Huawei_Nova_5", "Huawei_Nova_4", "Huawei_Nova_3", "Huawei_P10", "Huawei_P9", "Huawei_Honor_9", "Huawei_Honor_8", "Huawei_Y9", "Huawei_Y8"],
    "oneplus": ["OnePlus_9_Pro", "OnePlus_9", "OnePlus_8T", "OnePlus_8_Pro", "OnePlus_8", "OnePlus_7T_Pro", "OnePlus_7T", "OnePlus_7_Pro", "OnePlus_7", "OnePlus_6T", "OnePlus_6", "OnePlus_5T", "OnePlus_5", "OnePlus_3T", "OnePlus_3"]}

    fbcr = random.choice(fbcr_values)
    fblc_list = ["en_US", "en_PH", "tl_PH"]

    # Pick random manufacturer + device
    fbmf = random.choice(list(fbmf_fbdv_dict.keys()))
    fbdv = random.choice(fbmf_fbdv_dict[fbmf])
    width = random.choice([720, 1080, 1440, 2400])
    height = random.choice([1280, 1920, 2160, 3200])
    fblc = random.choice(fblc_list)

    # Build UA string (simplified Facebook Lite style)
    user_agent = (
        f"[FBAN/FB4A;FBAV/{random.randint(111,999)}.{random.randint(0,99)}.{random.randint(0,99)}.{random.randint(10,200)};"
        f"FBBV/{random.randint(1111111111,9999999999)};"
        f"FBDM/{{width={width},height={height}}};"
        f"FBLC/{fblc};FBRV/{random.randint(1111111111,9999999999)};"
        f"FBCR/{fbcr};FBMF/{fbmf};FBDV/{fbdv};FBMD/{fbdv};FBSN/Android;FBSV/{random.randint(6,13)};"
        f"FBOP/1;FBCA/arm64-v8a:;]"
    )

    return user_agent

import threading
import requests

file_lock = threading.Lock()  # make sure this is declared globally once

def Account_Extraction(uid_or_email, pw, path_file, extract_type, success_count, existing_uids):
    accessToken = '350685531728|62f8ce9f74b12f84c123cc23437a4a32'  # Example app token

    data = {
        'method': 'auth.login',
        'fb_api_req_friendly_name': 'authenticate',
        'fb_api_caller_class': 'com.facebook.account.login.protocol.Fb4aAuthHandler',
        'api_key': '62f8ce9f74b12f84c123cc23437a4a32',
        'email': uid_or_email,
        'password': pw,
        'access_token': accessToken
    }

    url = 'https://b-graph.facebook.com/auth/login?include_headers=false&decode_body_json=false&streamable_json_response=true'

    try:
        response = requests.post(url, data=data).json()

        if 'access_token' in response:
            token = response['access_token']
            session_key = response.get('session_key', '')
            machine_id = response.get('machine_id', '')
            secret = response.get('secret', '')
            uid = str(response.get('uid', uid_or_email))

            with file_lock:
                if uid in existing_uids:
                    print("    \033[1;37m───────────────────────────────────────────────────────────────\033[0m")
                    print(f"     \033[33m[DUPLICATE ACCOUNT]\033[0m: Already extracted → {uid}")
                    print("    \033[1;37m───────────────────────────────────────────────────────────────\033[0m")
                    return

                # Save uid|password|access_token
                with open(path_file, 'a', encoding='utf-8') as f:
                    f.write(f"{uid}|{pw}|{token}|{machine_id}|{session_key}\n")

                print("    \033[1;37m───────────────────────────────────────────────────────────────\033[0m")
                print(f"[SUCCESS] Extracted Account → {uid}|{pw}|{token}|{machine_id}|{session_key}")
                print("    \033[1;37m───────────────────────────────────────────────────────────────\033[0m")

                success_count.append(uid)
                existing_uids.add(uid)

        else:
            uid = str(response.get('uid', uid_or_email))  # fallback
            print("    \033[1;37m───────────────────────────────────────────────────────────────\033[0m")
            print(f"     \033[31m[FAILED]\033[0m: TO EXTRACT Account ─────> {uid_or_email}.")
            print("    \033[1;37m───────────────────────────────────────────────────────────────\033[0m")

    except Exception as e:
        print(f"[ERROR] {uid_or_email}: {str(e)}")

def account(accounts_file, token_output_path, extract_type):
    """Process the accounts and extract tokens concurrently."""
    success_count = []

    # Load existing uids to skip duplicates
    existing_uids = set()
    if os.path.exists(token_output_path):
        with open(token_output_path, 'r', encoding='utf-8') as f:
            existing_uids = {line.split('|')[0] for line in f.readlines()}

    try:
        with open(accounts_file, 'r', encoding='utf-8') as file:
            accounts = [line.strip() for line in file if '|' in line.strip()]

        if not accounts:
            print(f"No valid accounts found in {accounts_file}.")
            return

        with ThreadPoolExecutor(max_workers=30) as executor:
            futures = [
                executor.submit(
                    Account_Extraction, uid, pw, token_output_path, extract_type, success_count, existing_uids
                )
                for uid, pw in (acc.split('|') for acc in accounts)
            ]

            for future in futures:
                future.result()

        print("    \033[1;37m───────────────────────────────────────────────────────────────\033[0m")
        print(f"     \033[1;34m[SUCCESS]\033[0m: {len(success_count)} {extract_type}(s) successfully extracted.")
        print("    \033[1;37m───────────────────────────────────────────────────────────────\033[0m")

    except FileNotFoundError:
        print(f"File not found: {accounts_file}")

def Extract_Account():
    folder_path = "/sdcard/boostphere"
    logo()
    print_overview()
    print(f"    \033[34m───────────────────────────────────────────────────────────────\033[0m")
    print(f"     \033[31m[01] \033[32mFRA EXTRACT ACCOUNT")
    print(f"     \033[31m[02] \033[32mFRA EXTRACT PAGES")
    print(f"     \033[31m[03] \033[32mRPW EXTRACT ACCOUNT")
    print(f"     \033[31m[04] \033[32mRPW EXTRACT PAGES")
    print(f"    \033[34m───────────────────────────────────────────────────────────────\033[0m")
    save_choice = input(f"     \033[32mCHOICE: ").strip()

    if save_choice == '1':
        account_file = os.path.join(folder_path, "FRAACCOUNT.txt")
        extract_type = 'account'
    elif save_choice == '2':
        account_file = os.path.join(folder_path, "FRAPAGES.txt")
        extract_type = 'page'
    elif save_choice == '3':
        account_file = os.path.join(folder_path, "RPWACCOUNT.txt")
        extract_type = 'account'
    elif save_choice == '4':
        account_file = os.path.join(folder_path, "RPWPAGES.txt")
        extract_type = 'page'
    else:
        print("Invalid choice. Exiting.")
        return

    print(f"    \033[34m───────────────────────────────────────────────────────────────\033[0m")
    print(f"     \033[33mTHE FORMAT SHOULD BE \033[31muid|pass")
    print(f"    \033[34m───────────────────────────────────────────────────────────────\033[0m")
    file_path = input(f"     \033[33mPATH: ").strip()

    token_output_path = account_file

    account(file_path, token_output_path, extract_type)

def perform_post_reaction_bgraph(token_line, uid_url, reaction_type, proxy=None):
    """
    Send a Facebook reaction using b-graph.facebook.com (Android app style).
    token_line format: uid|page_id|page_token|user_agent
    """
    parts = token_line.strip().split('|')
    if len(parts) < 3:  # uid|password|access_token format
        return token_line, False, "Malformed line", "Unknown UA"

    uid = parts[0]              # original user_id
    page_id = parts[1]          # extracted page_id
    access_token = parts[2]     # page access token
    ua_bgraph = user_agentv1[3]        # user-agent

  # Delay between submissions

    react_url = f"https://b-graph.facebook.com/{uid_url}/reactions"
    params = {
        "type": reaction_type,
        "access_token": access_token
    }
    headers = {
        "User-Agent": ua_bgraph,
        "Authorization": f"OAuth {access_token}",
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "*/*",
        "Connection": "keep-alive"
    }
    proxies = {"http": proxy, "https": proxy} if proxy else None

    try:
        response = requests.post(
            react_url, headers=headers, data=params, proxies=proxies, timeout=10
        )
        data = {}
        try:
            data = response.json()
        except Exception:
            pass

        if response.status_code != 200 or "error" in data:
            return access_token, False, f"Error: {data.get('error', {}).get('message', 'Unknown')}", ua_bgraph

        # Verify reaction applied
        check_resp = requests.get(
            f"https://graph.facebook.com/{uid_url}?fields=reactions.summary(true)&access_token={access_token}",
            headers=headers, proxies=proxies, timeout=10
        )
        try:
            check_data = check_resp.json()
            summary = check_data.get("reactions", {}).get("summary", {})
            if summary.get("has_liked") or summary.get("total_count", 0) > 0:
                return access_token, True, "Reacted", ua_bgraph
            else:
                return access_token, False, "Reaction not applied", ua_bgraph
        except Exception:
            return access_token, False, "Verification failed", ua_bgraph

    except requests.RequestException as e:
        return token_line, False, f"Request error: {str(e)}", ua_bgraph


# ────────────────────────────── #
# Main Reactions Runner
# ────────────────────────────── #
def perform_reaction_pages():
    clear_screen()
    """Perform reactions based on user input for file choice, starting line, post link, reaction type, and number of reactions."""

    # Step 1: Ask the user which file to use
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }

    clear_screen()
    print_overview()
    print(f"""
 {white}CHOOSE TYPE OF REACTORS: 
 {blue}[1] {green}FRA ACCOUNT
 {blue}[2] {green}FRA PAGES
 {blue}[3] {green}RPW ACCOUNT
 {blue}[4] {green}RPW PAGES
 {red}[0] {red} EXIT
 {blue}───────────────────────────────────────────────────────────────\033[0m""")

    try:
        file_choice = int(input(f" {green}Choose: "))
        print(f" {blue}───────────────────────────────────────────────────────────────\033[0m")
        if file_choice not in file_options:
            print("Invalid choice.")
            return
        file_path = file_options[file_choice]
    except ValueError:
        print("Please enter a valid number.")
        return

    # Step 2: Load the tokens from the selected file
    try:
        with open(file_path, 'r') as file:
            tokens = [line.strip() for line in file.readlines() if line.strip()]
    except FileNotFoundError:
        print("File not found.")
        return
    except Exception as e:
        print(f"Error loading tokens: {e}")
        return

    available_tokens = len(tokens)

    if available_tokens == 0:
        print("No tokens available from the selected file.")
        return

    # Step 3: Ask the user for the starting line
    try:
        start_line = int(input(f" {green}Enter the starting line {red}(1 to {available_tokens}{red}): "))
        print(f" {blue}───────────────────────────────────────────────────────────────\033[0m")
        if start_line < 1 or start_line > available_tokens:
            print(f"Please enter a valid line number between 1 and {available_tokens}.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    tokens = tokens[start_line - 1:]

    # Step 4: Ask for the post link
    print(f" {green}FORMAT {yellow}: {red}https://www.facebook.com/100078043222260/posts/110105688267538/?mibextid=rS40aB7S9Ucbxw6v")
    print(f" {blue}───────────────────────────────────────────────────────────────\033[0m")
    z = input(f" {green}Enter the post link or ID: ")

    post_id = extract_post_ids_v1(z)
    if not post_id:
        post_id = get_combined_data(z)
    if not post_id:
        print("Unable to extract post ID from the URL!")
        return
    uid_url = post_id
    print(f" {blue}───────────────────────────────────────────────────────────────{reset}")
    print(f" {green}your post url is : {red}{uid_url}")
    print(f" {blue}───────────────────────────────────────────────────────────────{reset}")
    print(f""" {yellow}Choose the reaction type:
 {blue}[1] {green}LIKE
 {blue}[2] {green}LOVE
 {blue}[3] {green}WOW
 {blue}[4] {green}SAD
 {blue}[5] {green}ANGRY
 {blue}[6] {green}HAHA
 {blue}[7] {green}CARE
 {blue}───────────────────────────────────────────────────────────────\033[0m""")

    try:
        reaction_choice = int(input(f" {green}Choose: "))
        reaction_map = {
            1: "LIKE",
            2: "LOVE",
            3: "WOW",
            4: "SAD",
            5: "ANGRY",
            6: "HAHA",
            7: "CARE"
        }
        reaction_type = reaction_map.get(reaction_choice, None)
        if reaction_type is None:
            print("Invalid reaction choice.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    print(f" {blue}───────────────────────────────────────────────────────────────\033[0m")

    # Step 6: Number of reactions
    try:
        num_reactions = int(input(f" {yellow}Enter the number of reactions: "))
        print(f" {blue}───────────────────────────────────────────────────────────────\033[0m")
    except ValueError:
        print(f" {blue}───────────────────────────────────────────────────────────────\033[0m")
        print("Please enter a valid number for reactions.")
        return

    # Step 7: Perform reactions
    max_workers = 1
    reactions_count = 0
    total_successful_reactions = 0
    tokens_used = 0
    future_to_token = {}

    while total_successful_reactions < num_reactions and tokens_used < available_tokens:
        remaining_tokens = tokens[tokens_used:]
        tokens_batch = remaining_tokens[:num_reactions - total_successful_reactions]

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            for token in tokens_batch:
                # Submit each token with a 2–5s spacing (submission delay)
                future = executor.submit(perform_post_reaction_bgraph, token, uid_url, reaction_type, proxy=None)
                future_to_token[future] = token

            for future in as_completed(future_to_token):
                token = future_to_token[future]
                parts = token.split('|')
                page_id  = parts[0] if len(parts) > 0 else "Unknown"

                try:
                    access_token, success, response_text, ua_bgraph = future.result()
                    if success:
                        reactions_count += 1
                        total_successful_reactions += 1
                        print(f"     [REACTOR] {yellow}{page_id}{reset} ──> {green}SUCCESSFULL REACTED!{reset}")
                    else:
                        print(f"     [REACTOR] {yellow}{page_id}{reset} ──> {red}FAILED: {response_text}{reset}")
                except Exception as e:
                    print(f"Error processing token {token}: {e}")

        tokens_used += len(tokens_batch)

        if tokens_used >= available_tokens:
            print("No more tokens available.")
            break

    print("────────────────────────────────────────────")
    print(f"TOTAL SUCCESSFUL REACTIONS: {reactions_count}")


def Perform_React_Post_Photo_Video_Reels(token_line, uid_url, reaction_type):
    try:
        parts = token_line.strip().split('|')
        if len(parts) < 3: 
            return None, False, "Invalid token format", None

        uid = parts[0]
        access_token = parts[2]

        # your token file only has 5 parts, so UA is not stored; generate one
        ua = user_agint()  # returns a user agent string

        url = f"https://graph.facebook.com/{uid_url}/reactions"
        payload = {"type": reaction_type, "access_token": access_token}
        headers = {"User-Agent": ua}

        r = requests.post(url, data=payload, headers=headers)

        if r.status_code == 200:
            try:
                data = r.json()
                if data.get("success") is True:
                    return access_token, True, "Reacted", ua
                else:
                    return access_token, False, "Already reacted or no change", ua
            except Exception:
                return access_token, False, "Invalid JSON response", ua

        else:
            try:
                error_data = r.json().get("error", {})
                error_msg = error_data.get("message", "")
                error_code = error_data.get("code", "")

                if "Invalid OAuth access token" in error_msg:
                    return access_token, False, "Invalid Token", ua
                elif error_code == 190:
                    return access_token, False, "Token Expired", ua
                else:
                    return access_token, False, f"Error: {error_msg}", ua

            except Exception:
                return access_token, False, f"Error: {r.text}", ua

    except Exception as e:
        return None, False, f"Exception: {str(e)}", None

    
def move_bad_token(original_file, bad_token, reason):
    """Move a bad token into the proper file and remove it from the original file."""
    if reason == "restricted":
        save_file = "/sdcard/boostphere/ACCOUNTRESTRICTED.txt"
    elif reason == "invalid":
        save_file = "/sdcard/boostphere/INVALIDTOKEN.txt"
    else:
        return  # safety guard

    # Save token to the respective file
    with open(save_file, "a", encoding="utf-8") as f:
        f.write(bad_token.strip() + "\n")

    # Remove token from the original file
    with open(original_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
    updated = [line for line in lines if line.strip() != bad_token.strip()]
    with open(original_file, "w", encoding="utf-8") as f:
        f.writelines(updated)



def extract_post_id(url):
    patterns = [
        r'groups/(\d+)/permalink/(\d+)/',   # group posts
        r'(\d+)/posts/(\d+)/',              # user/page posts
        r'fbid=(\d+)',                      # photo posts
        r'story_fbid=(\d+)&id=(\d+)'        # story posts
    ]
    for p in patterns:
        match = re.search(p, url)
        if match:
            return "_".join(match.groups())
    return None

import itertools
import requests

# 🔑 Multiple read tokens here
READ_ACCESS_TOKENS = [
    "EAAAAUaZA8jlABPb7dGMZAdojkXZCZA5gQepYXCViOvhZBbnb44Ysv79MH5cfioWQKqMN5Y0neGBkWKKiCbKLEQwbE551NLsTx5GusoSEL7sqquY0ZCevYCrA7qcAFRA9juUtjlKvhFZAgqBy4R2T3yzZCQacZBMm1A2gQJjZCQLx7w8ZBn47K9cj7FO0dkb9IcM8ftkgyzaphlZCkwZDZD"
]

# cycle tokens endlessly
token_cycle = itertools.cycle(READ_ACCESS_TOKENS)

def get_reaction_count_for_type(post_url_or_id, reaction_type):
    """Get total count of a specific reaction type using summary(total_count) with token rotation."""
    post_id = post_url_or_id if "_" in post_url_or_id else extract_post_id(post_url_or_id)
    if not post_id:
        print("⛔ Cannot extract post ID from URL.")
        return 0

    tried_tokens = set()

    while len(tried_tokens) < len(READ_ACCESS_TOKENS):
        token = next(token_cycle)
        if token in tried_tokens:
            continue
        tried_tokens.add(token)

        url = (
            f"https://graph.facebook.com/v20.0/{post_id}"
            f"?fields=reactions.type({reaction_type}).summary(total_count).limit(0)"
            f"&access_token={token}"
        )

        try:
            resp = requests.get(url).json()
            if "error" in resp:
                print(f"⚠️ Token failed: {resp['error']['message']}")
                continue  # try next token

            count = resp.get("reactions", {}).get("summary", {}).get("total_count", 0)

            # ✅ Only add +1 if count ≥ 100
            return count 

        except Exception:
            continue

    print("⛔ All tokens failed")
    return 0

UID_LOG_DIR = "/sdcard/checker"
os.makedirs(UID_LOG_DIR, exist_ok=True)
USED_TOKENS_DIR = "/sdcard/checker/used_tokens"  # folder to store used tokens
os.makedirs(USED_TOKENS_DIR, exist_ok=True)

def save_used_uid_token(original_file, token_line):
    """
    Remove a used token line from the original file and save it in a separate file.
    
    Parameters:
    - original_file: path to the original token file
    - token_line: full token line that was used (uid|password|access_token)
    """

    # Define the file to save used tokens (same name as original file)
    file_name = os.path.basename(original_file)
    used_file = os.path.join(USED_TOKENS_DIR, file_name)

    # Save the used token
    with open(used_file, "a") as f:
        f.write(token_line.strip() + "\n")

    # Remove the token from the original file
    with open(original_file, "r") as f:
        lines = f.readlines()
    with open(original_file, "w") as f:
        for line in lines:
            if line.strip() != token_line.strip():  # keep all lines except the used one
                f.write(line)

def load_reacted_uids(post_id, reaction_type=None):
    if reaction_type:
        file_name = os.path.join(UID_LOG_DIR, f"reacted_{post_id}_{reaction_type}.txt")
    else:
        file_name = os.path.join(UID_LOG_DIR, f"reacted_{post_id}_all.txt")

    if os.path.exists(file_name):
        with open(file_name, "r") as f:
            return set(line.strip() for line in f if line.strip())
    return set()

def save_reacted_uid(post_id, uid, reaction_type=None):
    # Save for specific reaction type
    if reaction_type:
        file_type = os.path.join(UID_LOG_DIR, f"reacted_{post_id}_{reaction_type}.txt")
        with open(file_type, "a") as f:
            f.write(uid + "\n")

    # Save for general post log
    file_all = os.path.join(UID_LOG_DIR, f"reacted_{post_id}_all.txt")
    with open(file_all, "a") as f:
        f.write(uid + "\n")

def save_uid_ua(uid, ua, filename="/sdcard/boostphere/used_ua.txt"):
    try:
        with open(filename, "a", encoding="utf-8") as f:
            f.write(f"{uid}|{ua}\n")
    except Exception as e:
        print(f"Error saving UID-UA: {e}")

# ────────────── MAIN FUNCTION ────────────── #
def Perform_reactionV2():
    """Perform reactions based on user input, using token checker to skip already reacted UIDs.
       Adds pause every 20–30 tokens for airplane mode toggle (15–20s).
    """

    # Step 1: Ask the user which file to use
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }
    clear_screen()
    print_overview()
    print(f"""     {white}CHOOSE TYPE OF REACTORS: 
     {blue}[1] {green}FRA ACCOUNT 
     {blue}[2] {green}FRA PAGES
     {blue}[3] {green}RPW ACCOUNT
     {blue}[4] {green}RPW PAGES
     {red}[0]  {red} EXIT 
    {blue} ───────────────────────────────────────────────────────────────{reset}""")

    try:
        file_choice = int(input(f"    {green}Choose:  "))
        if file_choice not in file_options:
            print("Invalid choice.")
            return
        file_path = file_options[file_choice]
    except ValueError:
        print("Please enter a valid number.")
        return
    
    original_file = file_path  # store the original file path for moving used tokens

    # Step 2: Load tokens
    try:
        with open(file_path, 'r') as file:
            tokens = [line.strip() for line in file.readlines() if line.strip()]
    except Exception as e:
        print(f"Error loading tokens: {e}")
        return

    if not tokens:
        print("No tokens available from the selected file.")
        return

    # Step 3: Post ID input
    z = input(f"    {green}Enter the post link or ID{reset} : ")
    post_id = extract_post_ids_v1(z) or get_combined_data(z)
    if not post_id:
        print("Unable to extract post ID from the URL!")
        return
    print(f"    {green}Your post URL is : {red}{post_id}{reset}")

    # Step 4: Reaction type
    print(f"""    {yellow}Choose the reaction type:
     {BLUE}[1] {green}LIKE
     {BLUE}[2] {green}LOVE
     {BLUE}[3] {green}WOW
     {BLUE}[4] {green}SAD
     {BLUE}[5] {green}ANGRY
     {BLUE}[6] {green}HAHA
     {BLUE}[7] {green}CARE
    {BLUE}───────────────────────────────────────────────────────────────{reset}""")
    
    try:
        reaction_choice = int(input(f"     {green}Choose: "))
        reaction_map = {1: "LIKE", 2: "LOVE", 3: "WOW", 4: "SAD", 5: "ANGRY", 6: "HAHA", 7: "CARE"}
        reaction_type = reaction_map.get(reaction_choice)
        if not reaction_type:
            print("Invalid reaction choice.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    # Step 5: Number of reactions
    try:
        num_reactions = int(input(f"     {yellow}Enter the number of reactions: {reset}"))
    except ValueError:
        print("Please enter a valid number for reactions.")
        return

    # Step 6: Filter tokens using checker logs
    reacted_per_type = load_reacted_uids(post_id, reaction_type)
    reacted_per_post = load_reacted_uids(post_id)  # All types
    tokens = [t for t in tokens if t.split('|')[0] not in reacted_per_type and t.split('|')[0] not in reacted_per_post]

    if not tokens:
        print(f"⚠️ All tokens already reacted for post {post_id}. Nothing to do.")
        return
    if num_reactions > len(tokens):
        print(f"⛔ Not enough tokens to deliver {num_reactions} reactions.")
        return

    # Step 7: Fetch current count
    current_count = get_reaction_count_for_type(post_id, reaction_type)
    print(f"     {green}Current {blue}{reaction_type}{reset} count: {yellow}{current_count}{reset}")

    # ────────────── STEP 8: Processing loop with batch-based pausing ────────────── #
    max_workers = 10
    total_success = total_fail = restricted_count = invalid_count = already_reacted = 0

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(Perform_React_Post_Photo_Video_Reels, t, post_id, reaction_type): t
            for t in tokens[:num_reactions]  # only take as many tokens as needed
        }

        for future in as_completed(futures):
            token_line = futures[future]
            try:
                access_token, status, message, ua = future.result()
                uid = token_line.split('|')[0]

                if status is True and message == "Reacted":
                    total_success += 1
                    save_reacted_uid(post_id, uid, reaction_type)
                    save_used_uid_token(original_file, token_line)
                    save_uid_ua(uid, ua)  # <-- Save UID and UA here
                    print(f"     [REACTOR] {yellow}{uid}{reset} ──> {green}SUCCESSFULLY REACTED!{reset}")

                    if total_success >= num_reactions:
                        executor.shutdown(wait=False, cancel_futures=True)
                        break

                elif status is False and "Already reacted" in message:
                    already_reacted += 1
                    print(f"     [REACTOR] {yellow}{uid}{reset} ──> {yellow}SKIPPED (Already reacted){reset}")
                else:
                    total_fail += 1
                    if "190" in message or "Invalid" in message or "Token Expired" in message:
                        invalid_count += 1
                        move_bad_token(file_path, token_line, "invalid")
                        print(f"     [REACTOR] {yellow}{uid}{reset} ──> {red}INVALID TOKEN → moved{reset}")
                    elif any(x in message.lower() for x in ["368", "temporarily blocked", "abusive", "disallowed"]):
                        restricted_count += 1
                        move_bad_token(file_path, token_line, "restricted")
                        print(f"     [REACTOR] {yellow}{uid}{reset} ──> {red}ACCOUNT RESTRICTED → moved{reset}")
                    else:
                        print(f"     [REACTOR] {yellow}{uid}{reset} ──> {red}FAILED: {message}{reset}")

            except Exception as e:
                print(f"     [REACTOR] ERROR processing token: {e}")

    # Step 9: Summary
    print(f"{blue}───────────────────────────────────────────────────────────────{reset}")
    print(f"{green}TOTAL SUCCESSFUL REACTIONS : {total_success}{reset}")
    print(f"{yellow}TOTAL RESTRICTED MOVED : {restricted_count}{reset}")
    print(f"{yellow}TOTAL INVALID MOVED : {invalid_count}{reset}")
    print(f"{blue}───────────────────────────────────────────────────────────────{reset}")

import itertools
from concurrent.futures import ThreadPoolExecutor, as_completed

def Perform_random_reaction():
    """Perform reactions with random selection from user-chosen reaction groups."""
    
    # Step 1: Ask user which file to use
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }
    clear_screen()
    print_overview()
    print(f"""     {white}CHOOSE TYPE OF REACTORS: 
     {blue}[1] {green}FRA ACCOUNT 
     {blue}[2] {green}FRA PAGES
     {blue}[3] {green}RPW ACCOUNT
     {blue}[4] {green}RPW PAGES
     {red}[0]  {red} EXIT 
    {blue}───────────────────────────────────────────────────────────────{reset}""")

    try:
        file_choice = int(input(f"    {green}Choose: "))
        if file_choice not in file_options:
            print("Invalid choice.")
            return
        file_path = file_options[file_choice]
    except ValueError:
        print("Please enter a valid number.")
        return
    
    original_file = file_path

    # Step 2: Load tokens
    try:
        with open(file_path, 'r') as file:
            tokens = [line.strip() for line in file if line.strip()]
    except Exception as e:
        print(f"Error loading tokens: {e}")
        return

    if not tokens:
        print("No tokens available in selected file.")
        return

    # Step 3: Post ID input
    z = input(f"    {green}Enter the post link or ID{reset} : ")
    post_id = extract_post_ids_v1(z) or get_combined_data(z)
    if not post_id:
        print("Unable to extract post ID from the URL!")
        return
    print(f"    {green}Your post URL is : {red}{post_id}{reset}")

    # Step 4: Reaction group selection
    print(f"""    {yellow}Choose reaction group:
    {BLUE}[1] {green}LIKE + LOVE
    {BLUE}[2] {green}LIKE + LOVE + CARE
    {BLUE}[3] {green}LIKE + LOVE + CARE + WOW 
    {BLUE}[4] {green}LIKE + LOVE + CARE + WOW + SAD
    {BLUE}[5] {green}LIKE + LOVE + CARE + WOW + SAD + HAHA
    {BLUE}[6] {green}LIKE + LOVE + CARE + WOW + SAD + HAHA + ANGRY
    {BLUE}───────────────────────────────────────────────────────────────{reset}""")

    try:
        reaction_group_choice = int(input(f"     {green}Choose: "))
        reaction_groups = {
            1: ["LIKE", "LOVE"],
            2: ["LIKE", "LOVE", "CARE"],
            3: ["LIKE", "LOVE", "CARE", "WOW"],
            4: ["LIKE", "LOVE", "CARE", "WOW", "SAD"],
            5: ["LIKE", "LOVE", "CARE", "WOW", "SAD", "HAHA"],
            6: ["LIKE", "LOVE", "CARE", "WOW", "SAD", "HAHA", "ANGRY"]
        }
        selected_reactions = reaction_groups.get(reaction_group_choice)
        if not selected_reactions:
            print("Invalid choice.")
            return
        reaction_cycle = itertools.cycle(selected_reactions)
    except ValueError:
        print("Please enter a valid number.")
        return

    # Step 5: Number of reactions
    try:
        num_reactions = int(input(f"     {yellow}Enter the number of reactions: {reset}"))
    except ValueError:
        print("Please enter a valid number.")
        return

    # Step 6: Filter tokens using checker logs
    reacted_per_post = load_reacted_uids(post_id)
    tokens = [t for t in tokens if t.split('|')[0] not in reacted_per_post]

    if not tokens:
        print(f"⚠️ All tokens already reacted for post {post_id}. Nothing to do.")
        return
    if num_reactions > len(tokens):
        print(f"⛔ Not enough tokens to deliver {num_reactions} reactions.")
        return

    # Step 7: Processing loop with threading (no batch)
    max_workers = 10
    total_success = total_fail = restricted_count = invalid_count = already_reacted = 0

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(
                Perform_React_Post_Photo_Video_Reels,
                t,
                post_id,
                next(reaction_cycle)
            ): t for t in tokens[:num_reactions]
        }

        for future in as_completed(futures):
            token_line, reaction_used = futures[future]
            uid = token_line.split('|')[0]
            try:
                access_token, status, message, ua = future.result()

                if status and message == "Reacted":
                    total_success += 1
                    save_reacted_uid(post_id, uid, message)
                    save_used_uid_token(original_file, token_line)
                    save_uid_ua(uid, ua)  # <-- Save UID and UA here
                    print(f"     {yellow}{uid}{reset} ──> {green}SUCCESSFULLY REACTED!{reset} [{reaction_used}]{reset}")

                elif not status and "Already reacted" in message:
                    already_reacted += 1
                    print(f"     {yellow}{uid}{reset} ──> {yellow}SKIPPED (Already reacted){reset}")

                else:
                    total_fail += 1
                    if "190" in message or "Invalid" in message or "Token Expired" in message:
                        invalid_count += 1
                        move_bad_token(file_path, token_line, "invalid")
                        print(f"     {yellow}{uid}{reset} ──> {red}INVALID TOKEN → moved{reset} [{reaction_used}]{reset}")
                    elif any(x in message.lower() for x in ["368", "temporarily blocked", "abusive", "disallowed"]):
                        restricted_count += 1
                        move_bad_token(file_path, token_line, "restricted")
                        print(f"     {yellow}{uid}{reset} ──> {red}ACCOUNT RESTRICTED → moved{reset} [{reaction_used}]{reset}")
                    else:
                        print(f"     {yellow}{uid}{reset} ──> {red}FAILED: {message}{reset}")

            except Exception as e:
                print(f"     [REACTOR] ERROR processing token: {e}")

    # Step 8: Summary
    print(f"{blue}───────────────────────────────────────────────────────────────{reset}")
    print(f"{green}TOTAL SUCCESSFUL REACTIONS : {total_success}{reset}")
    print(f"{yellow}TOTAL RESTRICTED MOVED : {restricted_count}{reset}")
    print(f"{yellow}TOTAL INVALID MOVED : {invalid_count}{reset}")
    print(f"{blue}───────────────────────────────────────────────────────────────{reset}")


def perform_auto_follow(token_line, account_id, proxy=None):
    """
    Follow a Facebook account using a token line with UA.
    token_line format: uid|pw|token|session_key|machine_id|secret|ua_bgraph
    """
    parts = token_line.strip().split('|')
    if len(parts) < 3:
        return token_line, False, "Malformed line", "Unknown UA"

    uid = parts[0]
    pw = parts[1]  # not used
    access_token = parts[2]
    ua = user_agint()
    
    ua = parts[6] if len(parts) >= 7 else user_agint()

    headers = {
        "User-Agent": ua,
        "Accept": "application/json",
        "Authorization": f"Bearer {access_token}"
    }
    proxies = {"http": proxy, "https": proxy} if proxy else None

    try:
        url = f"https://b-graph.facebook.com/v23.0/{account_id}/subscribers"
        response = requests.post(url, headers=headers, proxies=proxies, timeout=10)
        
        try:
            data = response.json()
        except Exception:
            data = {}

        if response.status_code == 200:
            return access_token, True, "Successfully followed", ua
        elif "error" in data:
            return access_token, False, data["error"].get("message", "Unknown error"), ua
        else:
            return access_token, False, f"Failed with status {response.status_code}", ua

    except requests.exceptions.RequestException as e:
        return token_line, False, f"Request error: {str(e)}", ua


FOLLOWED_FILE = "followed_accounts.json"

def load_followed_uids(account_id):
    try:
        if not os.path.exists(FOLLOWED_FILE):
            return []
        with open(FOLLOWED_FILE, "r") as f:
            data = json.load(f)
        return data.get(str(account_id), [])
    except:
        return []

def save_followed_uid(account_id, uid):
    try:
        data = {}
        if os.path.exists(FOLLOWED_FILE):
            with open(FOLLOWED_FILE, "r") as f:
                data = json.load(f)
        if str(account_id) not in data:
            data[str(account_id)] = []
        if uid not in data[str(account_id)]:
            data[str(account_id)].append(uid)
        with open(FOLLOWED_FILE, "w") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        print(f"Error saving followed UID: {e}")


def extract_target_id(url):
    """
    Fetch the response from the given URL and extract only the `actrs` number.

    Args:
        url (str): The Facebook post or user URL.

    Returns:
        str: The `actrs` number, or None if not found.
    """
    headers = {
        'User-Agent': "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
        'Accept': "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        'cache-control': "max-age=0",
        'dpr': "2",
        'viewport-width': "980",
        'sec-ch-ua': "\"Google Chrome\";v=\"131\", \"Chromium\";v=\"131\", \"Not_A Brand\";v=\"24\"",
        'sec-ch-ua-mobile': "?0",
        'sec-ch-ua-platform': "\"Linux\"",
        'sec-ch-ua-platform-version': "\"\"",
        'sec-ch-ua-model': "\"\"",
        'sec-ch-ua-full-version-list': "\"Google Chrome\";v=\"131.0.6778.104\", \"Chromium\";v=\"131.0.6778.104\", \"Not_A Brand\";v=\"24.0.0.0\"",
        'sec-ch-prefers-color-scheme': "light",
        'upgrade-insecure-requests': "1",
        'sec-fetch-site': "same-origin",
        'sec-fetch-mode': "navigate",
        'sec-fetch-user': "?1",
        'sec-fetch-dest': "document",
        'accept-language': "en-US,en;q=0.9",
        'priority': "u=0, i",
        'Cookie': "sb=fuZTZ8Zyl9dXj5TFodlxDrGD; dpr=2; wd=980x1628; datr=fuZTZxL-gtbBjTkfeBq-VVDZ"
    }

    try:
        response = requests.get(url, headers=headers, timeout=10).text
        actrs_match = re.search(r'"actrs\\":\\"(\d+)\\"', response)
        if actrs_match:
            return actrs_match.group(1)
        return None  # actrs number not found
    except Exception as e:
        print(f"Error fetching actrs number: {e}")
        return None

def perform_auto_follow_function():
    """Automatically follow a target account using tokens and pages."""
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }

    clear_screen()
    print_overview()
    print(f"""     {white}CHOOSE TYPE OF FOLLOWERS: 
     {blue}[1] {green}FRA ACCOUNT 
     {blue}[2] {green}FRA PAGES
     {blue}[3] {green}RPW ACCOUNT
     {blue}[4] {green}RPW PAGES
     {red}[0]  {red} EXIT 
    {blue}───────────────────────────────────────────────────────────────{reset}""")

    # Select file
    try:
        file_choice = int(input(f"    {green}Choose the type of followers: "))
    except ValueError:
        print("Invalid input.")
        return

    file_path = file_options.get(file_choice)
    if not file_path:
        print("Invalid choice.")
        return

    # Load tokens
    try:
        with open(file_path, 'r') as file:
            tokens = [line.strip() for line in file if line.strip()]
    except FileNotFoundError:
        print("File not found.")
        return

    if not tokens:
        print("No tokens found in the selected file.")
        return

    # Target account URL
    account_url = input(f"    {yellow}Enter the target account URL: ")
    sample_token = tokens[0]
    sample_parts = sample_token.split('|')
    access_token_sample = sample_parts[2]
    ua_sample = sample_parts[6] if len(sample_parts) >= 7 else user_agint()
    account_id = extract_user_id_prof(account_url, ua=ua_sample, access_token=access_token_sample)
    if not account_id:
       account_id = extract_target_id(account_url)
    if not account_id:
       print("Could not extract numeric account ID from the URL.")

    print(f"    {blue}Target Account ID: {account_id}{blue}")

    # Follow limit
    try:
        follow_limit = int(input(f'    {red} LIMIT: '))
    except ValueError:
        print("Invalid number for follow limit.")
        return

    # Filter out already followed UIDs
    followed_per_account = load_followed_uids(account_id)
    tokens = [t for t in tokens if t.split('|')[0] not in followed_per_account]

    if not tokens:
        print(f"⚠️ All tokens already followed account {account_id}. Nothing to do.")
        print(f"   {blue}───────────────────────────────────────────────────────────────{reset}")
        print(f'     {green}SUCCESS: 0{reset}')
        print(f'     {red}FAILED: 0{reset}')
        return

    if follow_limit > len(tokens):
        print(f"  ⛔ Not enough unused tokens to reach the follow limit ({follow_limit}). Will use {len(tokens)} tokens instead.")
        follow_limit = len(tokens)

    follow_count = 0
    failed_count = 0
    current_index = 0

    # Perform follows
    with ThreadPoolExecutor(max_workers=10) as executor:
        while follow_count < follow_limit and current_index < len(tokens):
            futures = {}
            for i in range(current_index, min(current_index + (follow_limit - follow_count), len(tokens))):
                token_line = tokens[i]
                futures[executor.submit(perform_auto_follow, token_line, account_id)] = token_line

            for future in as_completed(futures):
                token_line = futures[future]
                uid = token_line.split('|')[0]
                try:
                    _, success, message, ua = future.result()
                    if success:
                        follow_count += 1
                        save_followed_uid(account_id, uid)
                        print(f"     {green}[USER]{reset} {yellow}{uid}{reset} ──> {green}SUCCESSFULLY FOLLOWED!{reset}")
                    else:
                        failed_count += 1
                        print(f"     {red}[USER]{reset} {yellow}{uid}{reset} ──> {red}FAILED TO FOLLOW! ↳ {message}")
                except Exception as e:
                    failed_count += 1
                    print(f"     {red}[USER]{reset} {yellow}{uid}{reset} ──> {red}ERROR: {e}")

            current_index += len(futures)

    # Summary
    print(f"{blue}───────────────────────────────────────────────────────────────{reset}")
    print(f'     {green}SUCCESS: {follow_count}{reset}')
    print(f'     {red}FAILED: {failed_count}{reset}')

def perform_auto_follow_page(token_line, account_id, proxy=None):
    """
    Follow a Facebook account using a token line with UA.
    token_line format: uid|page_id|page_token|user_agent
    """
    parts = token_line.strip().split('|')
    if len(parts) < 3:  # uid|password|access_token format
        return token_line, False, "Malformed line", "Unknown UA"

    uid         = parts[0]  # original user id
    page_id     = parts[1]  # page id (not always used here)
    access_token = parts[2] # page/user access token
    ua_bgraph   = user_agint  # user-agent



    headers = {
        "User-Agent": ua_bgraph,
        "Accept": "application/json",
        "Authorization": f"Bearer {access_token}"
    }
    proxies = {"http": proxy, "https": proxy} if proxy else None

    try:
        url = f"https://b-graph.facebook.com/v23.0/{account_id}/subscribers"
        response = requests.post(url, headers=headers, proxies=proxies, timeout=10)

        try:
            data = response.json()
        except Exception:
            data = {}

        if response.status_code == 200 and "error" not in data:
            return page_id, True, "Successfully followed", ua_bgraph
        elif "error" in data:
            return page_id, False, data["error"].get("message", "Unknown error"), ua_bgraph
        else:
            return page_id, False, f"Failed with status {response.status_code}", ua_bgraph

    except requests.exceptions.RequestException as e:
        return page_id, False, f"Request error: {str(e)}", ua_bgraph


def perform_auto_follow_for_page():
    """Automatically follow a target account using tokens and pages."""
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }

    clear_screen()
    print_overview()
    print(f"""     {white}CHOOSE TYPE OF FOLLOWERS: 
     {blue}[1] {green}FRA ACCOUNT 
     {blue}[2] {green}FRA PAGES
     {blue}[3] {green}RPW ACCOUNT
     {blue}[4] {green}RPW PAGES
     {red}[0]  {red} EXIT 
    {blue}───────────────────────────────────────────────────────────────\033[0m""")

    # Select file
    try:
        file_choice = int(input(f"    {green}Choose the type of followers: "))
    except ValueError:
        print("Invalid choice.")
        return

    print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
    file_path = file_options.get(file_choice)
    if not file_path:
        print("Invalid choice.")
        return

    # Load tokens
    try:
        with open(file_path, 'r') as file:
            tokens = [line.strip() for line in file.readlines() if line.strip()]
    except FileNotFoundError:
        print("File not found.")
        return

    if not tokens:
        print("No tokens found in the selected file.")
        return

    # Start line
    try:
        start_line = int(input(f"    {yellow}Enter the starting line (1 to {len(tokens)}): "))
    except ValueError:
        print("Invalid line number.")
        return

    print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
    tokens = tokens[start_line - 1:]

    # Get target account ID (numeric)
    account_url = input(f"   {yellow}Enter the target account URL: ")
    sample_parts = tokens[0].split('|')
    ua_sample = sample_parts[3]
    access_token_sample = sample_parts[2]
    account_id = extract_user_id_prof(account_url, ua=ua_sample, access_token=access_token_sample)

    if not account_id:
        print(f"{red}Invalid account ID or username.")
        return
    print(f"    {blue}Target Account ID: {account_id}{blue}")

    # Follow limit
    try:
        follow_limit = int(input(f'    {red}LIMIT: '))
    except ValueError:
        print("Invalid number for follow limit.")
        return

    print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")

    follow_count = 0
    failed_count = 0
    current_index = 0

    # Perform follows with threads
    with ThreadPoolExecutor(max_workers=5) as executor:
        while follow_count < follow_limit and current_index < len(tokens):
            futures = {}
            # Batch submit tokens
            for i in range(current_index, min(current_index + (follow_limit - follow_count), len(tokens))):
                token_line = tokens[i]
                futures[executor.submit(perform_auto_follow_page, token_line, account_id)] = token_line

            for future in as_completed(futures):
                token_line = futures[future]
                parts = token_line.split('|')
                page_id = parts[1] if len(parts) > 1 else "Unknown"

                try:
                    _, success, message, ua = future.result()
                    if success:
                        follow_count += 1
                        print(f"     {green}[PAGE] {yellow}{page_id}  {blue}───────> {green}SUCCESSFULLY FOLLOWED!")
                    else:
                        failed_count += 1
                        print(f"     {red}[PAGE] {yellow}{page_id}  {blue}───────> {red}FAILED TO FOLLOW! ↳ {message}")
                except Exception as e:
                    failed_count += 1
                    print(f"     {red}[PAGE] {yellow}{page_id}  {blue}───────> {red}ERROR: {e}")

            current_index += len(futures)

            if current_index >= len(tokens) and follow_count < follow_limit:
                current_index = 0  # Reuse tokens if needed

    print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
    print(f'     {green}SUCCESS: {follow_count}')
    print(f'     {red}FAILED: {failed_count}')

def load_tokens(file_path):
    """Load tokens from the specified file."""
    try:
        with open(file_path, 'r') as file:
            tokens = [line.strip() for line in file.readlines() if line.strip()]
        return tokens
    except Exception as e:
        print(f"Error loading tokens: {e}")
        return []
    
def make_http_request(method, url, headers=None, data=None, proxy=None):
    """Make an HTTP request with optional proxy."""
    try:
        proxies = {"http": proxy, "https": proxy} if proxy else None
        if method.upper() == 'POST':
            response = requests.post(url, headers=headers, data=data, proxies=proxies, timeout=10)
        elif method.upper() == 'GET':
            response = requests.get(url, headers=headers, proxies=proxies, timeout=10)
        else:
            print(f"Unsupported HTTP method: {method}")
            return None
        if response.status_code == 200:
            return response.json()
        else:
            return response.json()
    except Exception as e:
        print(f"HTTP request exception: {str(e)}")
        return None

def like_facebook_page(uid, token_line, proxy=None):
    """Only Like a Facebook page/profile using token line with UA."""
    parts = token_line.strip().split('|')
    
    if len(parts) < 3 : 
        return False, ["Malformed token line"]

    access_token = parts[2].strip()
    ua = parts[6].strip()

    headers = {
        'Authorization': f'Bearer {access_token}',
        'User-Agent': user_agint
    }

    messages = []
    # Like only
    like_url = f"https://graph.facebook.com/v20.0/{uid}/likes"
    like_resp = make_http_request('POST', like_url, headers=headers, proxy=proxy)
    if like_resp is None:
        messages.append("Like request failed")
        success = False
    elif 'error' in like_resp:
        messages.append(f"Like error: {like_resp['error'].get('message')}")
        success = False
    else:
        messages.append("Liked successfully")
        success = True

    return success, messages


def like_facebook_page_function():
    """Main function to manage Like actions only."""
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }
    clear_screen()
    print_overview()
    print(f"""     {white}CHOOSE TYPE OF REACTORS: 
     {blue}[1] {green}FRA ACCOUNT 
     {blue}[2] {green}FRA PAGES
     {blue}[3] {green}RPW ACCOUNT
     {blue}[4] {green}RPW PAGES
     {red}[0]  {red} EXIT 
    {blue}───────────────────────────────────────────────────────────────\033[0m""")

    try:
        file_choice = int(input(f"    {green}Choose:  "))
        if file_choice not in file_options:
            print("Invalid choice.")
            return
        file_path = file_options[file_choice]
    except ValueError:
        print("Please enter a valid number.")
        return

    tokens = load_tokens(file_path)
    total_tokens = len(tokens)
    if total_tokens == 0:
        print("No tokens available from the selected file.")
        return

    # Starting line input
    while True:
        try:
            start_line = int(input(f"Enter starting line (1 to {total_tokens}): "))
            if 1 <= start_line <= total_tokens:
                break
            else:
                print(f"Invalid line. Must be between 1 and {total_tokens}.")
        except ValueError:
            print("Enter a valid number.")

    tokens = tokens[start_line - 1:]
    max_limit = total_tokens - start_line + 1

    # Limit input
    while True:
        user_input = input(f"LIMIT (max {max_limit}, 0 to exit): ").strip()
        if user_input.lower() == "exit" or user_input == "0":
            print("Exiting...")
            return  # exit the function
        try:
            num_actions = int(user_input)
            if 1 <= num_actions <= max_limit:
                break
            else:
                print(f"Limit must be between 1 and {max_limit}.")
        except ValueError:
            print("Enter a valid number.")

    uid = input(f"    {green}Enter the Page/Profile UID or numeric ID: ").strip()
    print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")

    # Counters
    like_success = 0
    like_failed = 0

    # Perform actions with ThreadPoolExecutor
    from concurrent.futures import ThreadPoolExecutor, as_completed
    action_count = 0

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {}
        for token in tokens[:num_actions]:
            future = executor.submit(like_facebook_page, uid, token)
            futures[future] = token.split('|')[0]

        for future in as_completed(futures):
            user_id = futures[future]
            success, messages = future.result()
            action_count += 1

            if success:
                like_success += 1
            else:
                like_failed += 1

            # Color-code messages
            colored_msgs = []
            for msg in messages:
                if "successfully" in msg.lower():
                    colored_msgs.append(f"\033[1;32m{msg}\033[0m")  # green
                else:
                    colored_msgs.append(f"\033[1;31m{msg}\033[0m")  # red

            print(f"[{user_id}] {' | '.join(colored_msgs)} | Target UID: {uid}")

    # Final Summary
    print(f"\n===== SUMMARY for UID: {uid} =====")
    print(f"✅ Like Success: {like_success}")
    print(f"❌ Like Failed: {like_failed}")
    print("=================================")
    print(f"Completed {action_count} requested actions.\n")


def react_comment(token_line, uid_url, reaction_type, proxy=None):
    parts = token_line.strip().split('|')
    if len(parts) != 3:
        return token_line, False, "Malformed line", "Unknown UA"

    access_token = parts[2]
    ua = user_agentv1()

    url = f'https://graph.facebook.com/v18.0/{uid_url}/reactions'
    params = {'access_token': access_token, 'type': reaction_type}
    headers = {'User-Agent': user_agint, 'Accept': 'application/json'}
    proxies = {"http": proxy, "https": proxy} if proxy else None

    try:
        response = requests.post(url, params=params, headers=headers, proxies=proxies, timeout=10)
        try:
            data = response.json()
            if 'success' in data and data['success'] is True:
                return token_line, True, "Successfully reacted", ua
            elif 'error' in data:
                return token_line, False, data['error']['message'], ua
            else:
                return token_line, False, str(data), ua
        except json.JSONDecodeError:
            return token_line, False, response.text, ua
    except requests.exceptions.RequestException as e:
        return token_line, False, str(e), ua


def comment_react():
    """Perform comment reactions with auto-handling of restricted/invalid tokens."""
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }
    clear_screen()
    print_overview()
    print(f"""     {white}CHOOSE TYPE OF REACTORS: 
     {blue}[1] {green}FRA ACCOUNT 
     {blue}[2] {green}FRA PAGES
     {blue}[3] {green}RPW ACCOUNT
     {blue}[4] {green}RPW PAGES
     {red}[0]  {red} EXIT 
    {blue}───────────────────────────────────────────────────────────────{reset}""")

    try:
        file_choice = int(input(f"    {green}Choose:  "))
        print(f"    {blue}───────────────────────────────────────────────────────────────{reset}")
        if file_choice not in file_options:
            print("Invalid choice.")
            return
        file_path = file_options[file_choice]
    except ValueError:
        print("Please enter a valid number.")
        return

    # Step 2: Load tokens
    try:
        with open(file_path, 'r') as file:
            tokens = [line.strip() for line in file.readlines() if line.strip()]
    except Exception as e:
        print(f"Error loading tokens: {e}")
        return

    available_tokens = len(tokens)
    if available_tokens == 0:
        print("No tokens available from the selected file.")
        return

    # Step 3: Ask the user for the starting line
    try:
        start_line = int(input(f"    {green}Enter the starting line {red}(1 to {available_tokens}{red}): "))
        print(f"    {blue}───────────────────────────────────────────────────────────────{reset}")
        if start_line < 1 or start_line > available_tokens:
            print(f"Please enter a valid line number between 1 and {available_tokens}.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    tokens = tokens[start_line - 1:]

    # Step 4: Ask for comment link/ID
    fb_url = input(f"   {green}Enter Facebook comment link/ID: {reset}")
    uid_url = extract_facebook_uid_url(fb_url)
    if not uid_url:
        print("Unable to parse Facebook URL!")
        return

    # Handle pfbid/short links
    if uid_url.startswith("pfbid") or re.search(r'/share/v/', fb_url):
        ua_sample = tokens[0].split('|')[6]
        numeric_id = resolve_pfbid_to_numeric(fb_url, ua_sample)
        if "_" in uid_url:
            _, comment_id = uid_url.split("_")
            uid_url = f"{numeric_id}_{comment_id}"
        else:
            uid_url = numeric_id

    if "_" not in uid_url:
        comment_id = input(f"   {green}Enter COMMENT ID: {reset}")
        uid_url = f"{uid_url}_{comment_id}"
      
    # Step 5: Reaction type
    print(f"""    {yellow}Choose the reaction type:
     {blue}[1] {green}LIKE
     {blue}[2] {green}LOVE
     {blue}[3] {green}WOW
     {blue}[4] {green}SAD
     {blue}[5] {green}ANGRY
     {blue}[6] {green}HAHA
    {blue}───────────────────────────────────────────────────────────────{reset}""")
    
    try:
        reaction_choice = int(input(f"     {green}Choose: "))
        reaction_map = {1: "LIKE", 2: "LOVE", 3: "WOW", 4: "SAD", 5: "ANGRY", 6: "HAHA"}
        reaction_type = reaction_map.get(reaction_choice)
        if reaction_type is None:
            print("Invalid reaction choice.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    # Step 6: Number of reactions
    try:
        num_reactions = int(input(f"     {yellow}Enter the number of reactions: "))
        print(f"    {blue}───────────────────────────────────────────────────────────────{reset}")
    except ValueError:
        print("Please enter a valid number for reactions.")
        return

    # Step 7: Process reactions
    max_workers = 2
    reactions_count = 0
    total_successful_reactions = 0
    tokens_used = 0
    failed_reactions = 0
    restricted_count = 0
    invalid_count = 0

    while total_successful_reactions < num_reactions and tokens_used < available_tokens:
        remaining_tokens = tokens[tokens_used:]
        tokens_batch = remaining_tokens[:num_reactions - total_successful_reactions]

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_token = {executor.submit(react_comment, t, uid_url, reaction_type): t for t in tokens_batch}

            for future in as_completed(future_to_token):
                token = future_to_token[future]
                uid = token.split('|')[0]
                try:
                    _, success, response_text, _ = future.result()
                    if success:
                        reactions_count += 1
                        total_successful_reactions += 1
                        print(f"     {red}[REACTOR] {yellow}{uid}  {blue}───────> {green}SUCCESSFULLY REACTED TO COMMENT!{reset}")
                    else:
                        failed_reactions += 1
                        try:
                            error_data = json.loads(response_text).get("error", {})
                            error_code = error_data.get("code")

                            if error_code == 368:  # restricted
                                restricted_count += 1
                                print(f"     {red}[REACTOR] {yellow}{uid}  {blue}───────> {red}ACCOUNT RESTRICTED → moved to ACCOUNTRESTRICTED.txt{reset}")
                                move_bad_token(file_path, token, "restricted")

                            elif error_code == 190:  # invalid
                                invalid_count += 1
                                print(f"     {red}[REACTOR] {yellow}{uid}  {blue}───────> {red}INVALID TOKEN → moved to INVALIDTOKEN.txt{reset}")
                                move_bad_token(file_path, token, "invalid")

                            else:
                                print(f"     {red}[REACTOR] {yellow}{uid}  {blue}───────> {red}FAILED TO REACT: {response_text}{reset}")

                        except Exception:
                            print(f"     {red}[REACTOR] {yellow}{uid}  {blue}───────> {red}FAILED TO REACT: {response_text}{reset}")

                except Exception as e:
                    print(f"     {red}[REACTOR] {yellow}{uid}  {blue}───────> {red}ERROR: {e}{reset}")

        tokens_used += len(tokens_batch)
        if tokens_used >= available_tokens:
            print("No more tokens available.")
            break

    # Final summary
    print(f"{blue}───────────────────────────────────────────────────────────────{reset}")
    print(f"{green}TOTAL SUCCESSFUL REACTIONS: {total_successful_reactions}{reset}")
    print(f"{red}TOTAL FAILED REACTIONS: {failed_reactions}{reset}")
    print(f"{yellow}TOTAL RESTRICTED MOVED: {restricted_count}{reset}")
    print(f"{yellow}TOTAL INVALID MOVED: {invalid_count}{reset}")
    print(f"{blue}───────────────────────────────────────────────────────────────{reset}")

def comment_with_token(post_id, comment, access_token_line):
    # Extract the correct parts from your token format: uid|password|access_token|...
    parts = access_token_line.split('|')
    if len(parts) < 3:
        return f"Invalid token format: {access_token_line}"

    uid = parts[0]
    token = parts[2]
    user_agent = user_agint()
    try:
        auto_comment_url = f'https://graph.facebook.com/{post_id}/comments'
        params = {
            'message': comment,
            'access_token': token
        }
        headers = {
            'user-agent': user_agent # your custom UA function
        }
        time.sleep(1)
        response = requests.post(auto_comment_url, params=params, headers=headers)

        if response.status_code == 200:
            return f"     {red}[REACTOR] {yellow}{uid}  {blue}───────> {green}SUCCESSFULLY COMMENTED!"
        else:
            return f"{red}[FAILED] {uid} → {response.text}"

    except requests.exceptions.RequestException as e:
        return f"Request failed: {str(e)}"


def comment_function():
    """Perform comments using multiple tokens from a file."""

    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }
    clear_screen()
    print_overview()
    print(f"""     {white}CHOOSE TYPE OF REACTORS: 
     {yellow}[1] {green}FRA ACCOUNT 
     {yellow}[2] {green}FRA PAGES
     {yellow}[3] {green}RPW ACCOUNT
     {yellow}[4] {green}RPW PAGES
     {red}[0] {red}EXIT 
    {blue}───────────────────────────────────────────────────────────────{reset}\033[0m""")

    try:
        file_choice = int(input(f"     {green}Choose: "))
        if file_choice not in file_options:
            print("Invalid choice.")
            return
        file_path = file_options[file_choice]
    except ValueError:
        print("Please enter a valid number.")
        return

    try:
        with open(file_path, 'r') as file:
            tokens = [line.strip() for line in file if line.strip()]
    except Exception as e:
        print(f"Error loading tokens: {e}")
        return

    if not tokens:
        print("No tokens available.")
        return
    
    original_file = file_path

    try:
        start_line = int(input(f"    {green}Enter the starting line (1 to {len(tokens)}{reset}): "))
        if start_line < 1 or start_line > len(tokens):
            print("Invalid starting line.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    tokens = tokens[start_line - 1:]

    post_id = input(f"    {green}Enter the post ID or link : {reset}")
    post_id = get_combined_data(post_id)

    try:
        num_comments = int(input(f"    {red}Enter the number of comments: {reset}"))
        if num_comments <= 0:
            print("Must be greater than 0.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    comments_input = input(f"    {green}Enter all comments separated by commas:{reset}")
    comments_list = [c.strip() for c in comments_input.split(',')][:num_comments]

    try:
        num_accounts = int(input(f"   {green}Enter number of accounts to use (1 to {reset}{len(tokens)}): "))
        if num_accounts <= 0 or num_accounts > len(tokens):
            print("Invalid number of accounts.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    random.shuffle(comments_list)
    comments_count = 0
    max_workers = 2
    
    print("Starting comments...")
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_data = {
            executor.submit(comment_with_token, post_id, comments_list[i % len(comments_list)], tokens[i]):
            (tokens[i], comments_list[i % len(comments_list)])
            for i in range(num_accounts)
        }

        for future in as_completed(future_to_data):
            token_line, comment_text = future_to_data[future]
            result = future.result()
            if "SUCCESSFULLY" in result:
                comments_count += 1
                save_used_uid_token(original_file, token_line)
                print(f"{result} ─ Comment: {green}{comment_text}{white}")
            else:
                print(result)

    print(f"Total comments made: {comments_count}")

def extract_post_comment_id(url: str):
    """Extract a valid post_id or comment_id from a Facebook URL."""
    try:
        # If the URL has comment_id param → return comment_id
        comment_match = re.search(r'comment_id=(\d+)', url)
        if comment_match:
            return comment_match.group(1)

        # If the URL has fbid param → return fbid
        fbid_match = re.search(r'fbid=(\d+)', url)
        if fbid_match:
            return fbid_match.group(1)

        # If the URL has /posts/<id> → return post id
        post_match = re.search(r'/posts/(\d+)', url)
        if post_match:
            return post_match.group(1)

        # If the URL has /videos/<id> → return video id
        video_match = re.search(r'/videos/(\d+)', url)
        if video_match:
            return video_match.group(1)

        return None
    except Exception:
        return None
    
def reply_comment(target_id, comment, access_token_line):
    """Comment on a post or reply to a comment using a dedicated token."""
    parts = access_token_line.split('|')
    if len(parts) < 3 : 
        return False, "Token format error", None, None

    uid = parts[0]
    token = parts[2]
    ua = user_agint()

    if not token.startswith(("EA", "EAA")):
        return False, "Invalid token", None, None

    try:
        url = f'https://graph.facebook.com/v19.0/{target_id}/comments'
        params = {'message': comment, 'access_token': token}
        headers = {'user-agent': ua}

        time.sleep(1)
        response = requests.post(url, params=params, headers=headers)

        if response.ok:
            return True, "", f"{uid} → Commented: {comment}", None
        else:
            return False, response.text, None, None

    except requests.exceptions.RequestException as e:
        return False, str(e), None, None

def comment_reply():
    clear_screen()
    print_overview()
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }
    print(f"""CHOOSE TYPE OF REACTORS: 
     [1] FRA ACCOUNT 
     [2] FRA PAGES
     [3] RPW ACCOUNT
     [4] RPW PAGES
     [0] EXIT
───────────────────────────────────────────────────────────────""")
    
    try:
        file_choice = int(input("Choose: "))
        if file_choice not in file_options:
            print(f"{RED}Invalid choice{RESET}")
            return
        file_path = file_options[file_choice]
    except ValueError:
        print(f"{RED}Please enter a valid number{RESET}")
        return
    
    original_file = file_path

    # Load tokens
    try:
        with open(file_path, 'r') as f:
            tokens = [line.strip() for line in f if line.strip()]
    except Exception as e:
        print(f"{RED}Error loading tokens:{RESET} {e}")
        return

    if not tokens:
        print(f"{RED}No tokens available{RESET}")
        return

    # Starting line
    try:
        start_line = int(input(f"Enter starting line (1-{len(tokens)}): "))
        if start_line < 1 or start_line > len(tokens):
            print(f"{RED}Invalid line number{RESET}")
            return
    except ValueError:
        print(f"{RED}Please enter a valid number{RESET}")
        return

    tokens = tokens[start_line-1:]

    # Post URL
    url = input("Enter the post URL (with comment_id if replying): ")
    post_id_comment = extract_post_comment_id(url)
    if not post_id_comment:
        print(f"{RED}Invalid URL or missing comment_id{RESET}")
        return

    # Comments input
    comments_input = input("Enter all comments separated by commas: ")
    comments_list = [c.strip() for c in comments_input.split(',') if c.strip()]
    if not comments_list:
        print(f"{RED}No comments entered{RESET}")
        return
    num_comments = len(comments_list)

    # Number of accounts
    try:
        num_accounts = int(input(f"Enter number of accounts to use (1-{len(tokens)}): "))
        if num_accounts <= 0 or num_accounts > len(tokens):
            print(f"{RED}Invalid number of accounts{RESET}")
            return
    except ValueError:
        print(f"{RED}Please enter a valid number{RESET}")
        return

    tokens = tokens[:num_accounts]

    print("Starting comment replies...")

    success_count = 0
    restricted_count = 0
    invalid_count = 0

    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {}
        for i in range(num_accounts):
            comment_text = comments_list[i % num_comments]
            futures[executor.submit(reply_comment, post_id_comment, comment_text, tokens[i])] = (tokens[i], comment_text)

        for future in as_completed(futures):
            token_line, comment_text = futures[future]
            uid = token_line.split("|")[0] if "|" in token_line else "Unknown"

            try:
                success, response_text, message, _ = future.result()
                if success:
                    success_count += 1
                    save_reacted_uid(post_id_comment)
                    save_used_uid_token(original_file, token_line)
                    print(f"     {GREEN}[REPLY] {YELLOW}{uid}  {BLUE}───────> {GREEN}SUCCESSFULLY REPLIED{RESET} ─ Comment: {WHITE}{comment_text}{RESET}")
                else:
                    try:
                        error_data = json.loads(response_text).get("error", {})
                        error_code = error_data.get("code")
                    except Exception:
                        error_code = None

                    if error_code == 368:  # restricted
                        restricted_count += 1
                        print(f"     {RED}[REPLY] {YELLOW}{uid}  {BLUE}───────> {RED}ACCOUNT RESTRICTED → moved to ACCOUNTRESTRICTED.txt{RESET}")
                        move_bad_token(file_path, token_line, "restricted")

                    elif error_code == 190:  # invalid
                        invalid_count += 1
                        print(f"     {RED}[REPLY] {YELLOW}{uid}  {BLUE}───────> {RED}INVALID TOKEN → moved to INVALIDTOKEN.txt{RESET}")
                        move_bad_token(file_path, token_line, "invalid")

                    else:
                        print(f"     {RED}[REPLY] {YELLOW}{uid}  {BLUE}───────> {RED}FAILED TO REPLY: {response_text}{RESET}")

            except Exception as e:
                print(f"     {RED}[REPLY] {YELLOW}{uid}  {BLUE}───────> {RED}ERROR: {e}{RESET}")

    print(f"\n{blue}[REPLY] Process finished! ✅{reset}")
    print(f"{green}Successful replies: {success_count}{reset}")
    print(f"{red}Restricted accounts: {restricted_count}{reset}")
    print(f"{red}Invalid tokens: {invalid_count}{reset}")

def extract_group_id(group_input):
    """Extract numeric group ID from a URL or return input if already numeric."""
    match = re.search(r'groups/(\d+)', group_input)
    if match:
        return match.group(1)
    if group_input.isdigit():
        return group_input
    return None

def join_groupv1(group_id, profile_id, token_line):
    """Attempt to join a group using uid|pw|access_token|cookie|device_id|secret|UA format."""
    parts = token_line.strip().split('|')
    if len(parts) < 3:
        print(f"Invalid token format: {token_line}")
        return False

    uid = parts[0]
    access_token = parts[2]
    user_agent = user_agint()

    try:
        url = f'https://graph.facebook.com/{group_id}/members/{profile_id}'
        params = {'access_token': access_token}
        headers = {'user-agent': user_agent}
        response = requests.post(url, params=params, headers=headers)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False

from concurrent.futures import ThreadPoolExecutor, as_completed

def perform_group_join():
    """Perform group joins based on user input."""
    blue = "\033[34m"
    red = "\033[31m"
    green = "\033[32m"
    yellow = "\033[33m"
    reset = "\033[0m"

    clear_screen()
    print_overview()

    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }

    print(f""" {blue}CHOOSE TYPE OF ACCOUNTS TO JOIN GROUP:{reset}
 {yellow}[1]{reset} {green}FRA ACCOUNT
 {yellow}[2]{reset} {green}FRA PAGES
 {yellow}[3]{reset} {green}RPW ACCOUNT
 {yellow}[4]{reset} {green}RPW PAGES
 {red}[0]{reset} EXIT
 {blue}───────────────────────────────────────────────────────────────{reset}""")

    try:
        file_choice = int(input(f"{green}Choose: {reset}"))
        if file_choice not in file_options:
            print(f"{red}Invalid choice{reset}")
            return
        file_path = file_options[file_choice]
    except ValueError:
        print(f"{red}Please enter a valid number{reset}")
        return
    
    original_file = file_path

    try:
        with open(file_path, 'r', encoding="utf-8") as f:
            tokens = [line.strip() for line in f if line.strip()]
    except Exception as e:
        print(f"{red}Error loading tokens: {e}{reset}")
        return

    if not tokens:
        print(f"{red}No tokens available{reset}")
        return

    try:
        start_line = int(input(f"{green}Enter starting line (1 to {len(tokens)}): {reset}"))
        if start_line < 1 or start_line > len(tokens):
            print(f"{red}Invalid line number{reset}")
            return
    except ValueError:
        print(f"{red}Please enter a valid number{reset}")
        return

    tokens = tokens[start_line - 1:]

    group_id_input = input(f"{green}Enter the group ID or URL: {reset}")
    group_id = extract_group_id(group_id_input)
    if not group_id:
        print(f"{red}Invalid group ID{reset}")
        return

    try:
        num_tokens = int(input(f"{green}Enter number of accounts to join: {reset}"))
        if num_tokens <= 0 or num_tokens > len(tokens):
            print(f"{red}Number exceeds available tokens{reset}")
            return
    except ValueError:
        print(f"{red}Invalid number{reset}")
        return

    join_count = 0
    failed_count = 0
    max_workers = 2

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_uid = {}
        for token in tokens[:num_tokens]:
            parts = token.split('|')
            if len(parts) < 3:
                print(f"{red}[FAILED]{reset} Invalid token format: {yellow}{token}{reset}")
                continue

            uid = parts[0]               # UID is first part
            # access_token = parts[2]    # still available if needed
            future = executor.submit(join_groupv1, group_id, uid, token)
            future_to_uid[future] = uid

        for future in as_completed(future_to_uid):
            uid = future_to_uid[future]
            try:
                success = future.result()
                if success:
                    join_count += 1
                    save_reacted_uid(group_id, uid)
                    save_used_uid_token(original_file, token)
                    print(f"{green}[SUCCESS]{reset} {uid} joined group {group_id}")
                else:
                    failed_count += 1
                    print(f"{red}[FAILED]{reset} {uid} could not join group {group_id}")
            except Exception as e:
                print(f"{red}Error processing UID {uid}: {e}{reset}")

    print(f"{blue}───────────────────────────────────────────────────────────────{reset}")
    print(f"{green}TOTAL SUCCESSFUL: {join_count}{reset}")
    print(f"{red}TOTAL FAILED: {failed_count}{reset}")


def share_private(fb_token_line, post_url, privacy="SELF"):
    parts = fb_token_line.strip().split('|')
    if len(parts) < 3:  # uid|password|access_token format
        return False  # Malformed line
    uid = parts[0]
    token = parts[2]
    ua = user_agentv1()
    fb_url = 'https://graph.facebook.com/v13.0/me/feed'
    data = {
        'link': post_url,
        'published': '0',
        'privacy': f'{{"value":"{privacy}"}}',
        'access_token': token
    }
    headers = {'User-Agent': ua}
    try:
        resp = rq.post(fb_url, data=data, headers=headers, timeout=10).json()
        return 'id' in resp
    except Exception:
        return False

# ========== Main Share Function ==========
def perform_share_private():
    """Perform shares based on user input for file choice, starting line, post link, and number of shares."""
    # Step 1: File selection menu
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }
    clear_screen()
    print(f"""     {white}CHOOSE TYPE OF SHARERS: 
     {blue}[1] {green}FRA ACCOUNT 
     {blue}[2] {green}FRA PAGES
     {blue}[3] {green}RPW ACCOUNT
     {blue}[4] {green}RPW PAGES
     {red}[0]  {red} EXIT 
    {blue}───────────────────────────────────────────────────────────────\033[0m""")  
    
    try:
        file_choice = int(input(f"    {green}Choose:  "))
        print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
        if file_choice == 0:
            return
        if file_choice not in file_options:
            print("Invalid choice.")
            return
        file_path = file_options[file_choice]
    except ValueError:
        print("Please enter a valid number.")
        return

    # Step 2: Load tokens
    tokens = load_tokens(file_path)
    total_tokens = len(tokens)
    if total_tokens == 0:
        print("⛔ No tokens available in file.")
        return
    print(f"📌 Total tokens in file: {total_tokens}")

    # Step 3: Ask start line
    try:
        start_line = int(input(f"    {green}Enter the starting line {red}(1 to {total_tokens}{red}): "))
        print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
        if start_line < 1 or start_line > total_tokens:
            print(f"Please enter a valid line number between 1 and {total_tokens}.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    available_from_start = total_tokens - (start_line - 1)
    print(f"📌 Tokens available from line {start_line}: {available_from_start}")
    tokens = tokens[start_line - 1:]

    # Step 4: Ask for post URL
    print(f"    {green}FORMAT {yellow}: {red}https://www.facebook.com/100078043222260/posts/110105688267538/?mibextid=rS40aB7S9Ucbxw6v")
    print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
    post_url = input(f"   {green}Enter the Facebook post URL: ").strip()

    # Handle /share/ redirects
    if '/share/' in post_url:
        try:
            response = rq.get(post_url, headers={'User-Agent': 'Mozilla/5.0'}, allow_redirects=True, timeout=10)
            post_url = response.url
            print(f"🔄 Redirect resolved. Final URL: {post_url}")
        except Exception as e:
            print(f"⚠️ Error following redirect: {e}")
            return

    # Step 5: Ask desired number of shares (NO LIMIT check)
    try:
        max_shares = int(input(f"     {yellow}Enter your desired number of shares: "))
        if max_shares < 1:
            print("Please enter a number greater than 0.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    # Reuse tokens if desired shares > available tokens
    if max_shares > len(tokens):
        print(f"⚠️ Desired shares ({max_shares}) exceed available tokens ({len(tokens)}).")
        repeats = (max_shares // len(tokens)) + 1
        tokens = (tokens * repeats)[:max_shares]
    else:
        tokens = tokens[:max_shares]

    # Step 6: Share loop
    completed = 0
    completed_lock = threading.Lock()
    failed_uids = []

    def worker(fb_token_line):
        nonlocal completed
        parts = fb_token_line.strip().split('|')
        uid = parts[0] if parts else "Unknown"

        success = share_private(fb_token_line, post_url, privacy="EVERYONE")
        if success:
            with completed_lock:
                completed += 1
                print(f"✅ Shares completed: {completed}/{max_shares}", end='\r')
        else:
            with completed_lock:
                failed_uids.append(uid)

    print("\n🚀 Starting share process...\n")
    with ThreadPoolExecutor(max_workers=10) as exe:
        for fb_token_line in tokens:
            exe.submit(worker, fb_token_line)

    # Step 7: Results
    print(f"\n✅ Finished. Total shares: {completed}/{max_shares}")
    if failed_uids:
        print("❌ Failed UIDs:")
        for uid in failed_uids:
            print(uid)
    print()

    
def share_public(fb_token_line, post_url, privacy="EVERYONE"):
    parts = fb_token_line.strip().split('|')
    if len(parts) < 3:  # uid|password|access_token format
        return False  # Malformed line
    uid = parts[0]
    token = parts[2]
    ua_bgraph = user_agentv1
    ua = user_agentv1()
    fb_url = 'https://graph.facebook.com/v13.0/me/feed'
    data = {
        'link': post_url,
        'published': '1',
        'privacy': f'{{"value":"{privacy}"}}',
        'access_token': token
    }
    headers = {'User-Agent': ua}
    try:
        resp = rq.post(fb_url, data=data, headers=headers, timeout=10).json()
        return 'id' in resp
    except Exception:
        return False

# ========== Main Share Function ==========

def perform_share_public():
    """Perform shares based on user input for file choice, starting line, post link, and number of shares."""
    # Step 1: File selection menu
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }
    clear_screen()
    print_overview()
    print(f"""     {white}CHOOSE TYPE OF SHARERS: 
     {blue}[1] {green}FRA ACCOUNT 
     {blue}[2] {green}FRA PAGES
     {blue}[3] {green}RPW ACCOUNT
     {blue}[4] {green}RPW PAGES
     {red}[0]  {red} EXIT 
    {blue}───────────────────────────────────────────────────────────────\033[0m""")  
    
    try:
        file_choice = int(input(f"    {green}Choose:  "))
        print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
        if file_choice == 0:
            return
        if file_choice not in file_options:
            print("Invalid choice.")
            return
        file_path = file_options[file_choice]
    except ValueError:
        print("Please enter a valid number.")
        return

    # Step 2: Load tokens
    tokens = load_tokens(file_path)
    total_tokens = len(tokens)
    if total_tokens == 0:
        print("⛔ No tokens available in file.")
        return
    print(f"📌 Total tokens in file: {total_tokens}")

    # Step 3: Ask start line
    try:
        start_line = int(input(f"    {green}Enter the starting line {red}(1 to {total_tokens}{red}): "))
        print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
        if start_line < 1 or start_line > total_tokens:
            print(f"Please enter a valid line number between 1 and {total_tokens}.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    available_from_start = total_tokens - (start_line - 1)
    print(f"📌 Tokens available from line {start_line}: {available_from_start}")
    tokens = tokens[start_line - 1:]

    # Step 4: Ask for post URL
    print(f"    {green}FORMAT {yellow}: {red}https://www.facebook.com/100078043222260/posts/110105688267538/?mibextid=rS40aB7S9Ucbxw6v")
    print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
    post_url = input(f"   {green}Enter the Facebook post URL: ").strip()

    # Handle /share/ redirects
    if '/share/' in post_url:
        try:
            response = rq.get(post_url, headers={'User-Agent': 'Mozilla/5.0'}, allow_redirects=True, timeout=10)
            post_url = response.url
            print(f"🔄 Redirect resolved. Final URL: {post_url}")
        except Exception as e:
            print(f"⚠️ Error following redirect: {e}")
            return

    # Step 5: Ask max shares
    try:
        max_shares = int(input(f"     {yellow}Maximum number of shares to send (max {available_from_start}): "))
        if max_shares < 1 or max_shares > available_from_start:
            print(f"Please enter a number between 1 and {available_from_start}.")
            return
    except ValueError:
        print("Please enter a valid number.")
        return

    tokens_to_use = tokens[:max_shares]

    # Step 6: Share loop
    completed = 0
    completed_lock = threading.Lock()
    failed_uids = []

    def worker(fb_token_line):
        nonlocal completed
        parts = fb_token_line.strip().split('|')
        uid = parts[0] if parts else "Unknown"

        success = share_public(fb_token_line, post_url, privacy="EVERYONE")
        if success:
            with completed_lock:
                completed += 1
                print(f"✅ Shares completed: {completed}/{max_shares}", end='\r')
        else:
            with completed_lock:
                failed_uids.append(uid)



    print("\n🚀 Starting share process...\n")
    with ThreadPoolExecutor(max_workers=1) as exe:
        for fb_token_line in tokens_to_use:
            exe.submit(worker, fb_token_line)

    # Step 7: Results
    print(f"\n✅ Finished. Total shares: {completed}/{max_shares}")
    if failed_uids:
        print("❌ Failed UIDs:")
        for uid in failed_uids:
            print(uid)
    print()

def refresh_token(uid, pw, old_machine):
    """
    Refresh Facebook token using the same machine_id + UA for a stable long-lived token.
    Returns: (access_token, session_key, machine_id, secret) or (None, None, None, None) on failure.
    """
    accessToken = '350685531728|62f8ce9f74b12f84c123cc23437a4a32'  # FB4A App Token

    data = {
        'method': 'auth.login',
        'fb_api_req_friendly_name': 'authenticate',
        'fb_api_caller_class': 'com.facebook.account.login.protocol.Fb4aAuthHandler',
        'api_key': '62f8ce9f74b12f84c123cc23437a4a32',
        'email': uid,
        'password': pw,
        'access_token': accessToken,
        'machine_id': old_machine,   # <-- Reuse old machine_id
        'device_id': old_machine     # <-- Reuse as device_id too
    }

    try:
        response = requests.post(
            'https://b-graph.facebook.com/auth/login?include_headers=false&decode_body_json=false&streamable_json_response=true',
            data=data, timeout=15
        ).json()

        if 'access_token' in response:
            token = response['access_token']
            session_key = response.get('session_key', '')
            machine_id = response.get('machine_id', old_machine)
            secret = response.get('secret', '')
            return token, session_key, machine_id, secret

        else:
            print(f"[FAILED] {uid}: {response}")
            return None, None, None, None

    except Exception as e:
        print(f"[ERROR] {uid}: {e}")
        return None, None, None, None
        
def val_status(token_line):
    """
    Check a Facebook token and return its status.
    token_line format: uid|pw|token|session_key|machine_id|secret|ua_bgraph
    Returns: status string ("Alive", "Expired", "Checkpoint", "Disabled", "Invalid", "Malformed", "Request failed")
    """
    parts = token_line.strip().split('|')
    if len(parts) < 3:  # uid|password|access_token format
        return "Malformed"

    token = parts[2]
    ua_bgraph = user_agint
    ua = user_agint()

    url = f"https://graph.facebook.com/v20.0/me?access_token={token}"
    headers = {"User-Agent": ua}
  # Delay between submissions

    for attempt in range(3):
        try:
            response = requests.get(url, headers=headers, timeout=10)
            try:
                data = response.json()
            except ValueError:
                if attempt < 2:
                    time.sleep(1)
                    continue
                print(f"[WARN] Non-JSON response for token {token}: {response.text[:100]}")
                return "Request failed"

            if response.status_code == 200 and "id" in data:
                return "Alive"
            elif "error" in data:
                err = data["error"]
                code = err.get("code")
                if code == 102:
                    return "Checkpoint"
                elif code == 368:
                    return "Disabled"
                elif code in [190, 102, 10]:  # common invalid codes
                    return "Expired"
                else:
                    return f"Invalid (code {code})"
            else:
                return "Request failed"

        except requests.RequestException as e:
            if attempt < 2:
                time.sleep(1)
                continue
            print(f"[ERROR] Request failed for token {token}: {e}")
            return "Request failed"

    return "Request failed"

def refresh_token_extraction():
    """Main menu for token extraction (formerly extraction)."""
    clear_screen()
    print_overview()
    print(f"     {white}[1] {yellow}EXTRACT {red}ACCOUNT")
    print(f"     {white}[2] {yellow}EXTRACT {red}PAGES")
    print("     \033[1;34m───────────────────────────────────────────────────────────────\033[0m")
    choice = input(f"     {green}CHOICE: ").strip() 
    if choice == '1':
        refresh_token_ui2()
    elif choice == '2':
        refresh_token_ui2()
    else:
        print(f"     {red}INVALID CHOICE")

# ------------------------
def refresh_token_ui2():
    """UI for selecting file type and input for extraction (formerly axl1)."""
    clear_screen()
    print_overview()
    folder_path = "/sdcard/boostphere"
    print(f"    \033[34m───────────────────────────────────────────────────────────────\033[0m")
    print(f"     \033[31m[01] \033[32mFRA EXTRACT ACCOUNT")
    print(f"     \033[31m[02] \033[32mFRA EXTRACT PAGES")
    print(f"     \033[31m[03] \033[32mRPW EXTRACT ACCOUNT")
    print(f"     \033[31m[04] \033[32mRPW EXTRACT PAGES")
    print(f"    \033[34m───────────────────────────────────────────────────────────────\033[0m")
    
    save_choice = input(f"     \033[32mCHOICE: ").strip()

    if save_choice == '1':
        account_file = os.path.join(folder_path, "FRAACCOUNT.txt")
        extract_type = 'account'
    elif save_choice == '2':
        account_file = os.path.join(folder_path, "FRAPAGES.txt")
        extract_type = 'page'
    elif save_choice == '3':
        account_file = os.path.join(folder_path, "RPWACCOUNT.txt")
        extract_type = 'account'
    elif save_choice == '4':
        account_file = os.path.join(folder_path, "RPWPAGES.txt")
        extract_type = 'page'
    else:
        print("Invalid choice. Exiting.")
        return

    print(f"    \033[34m───────────────────────────────────────────────────────────────\033[0m")
    print(f"     \033[33mTHE FORMAT SHOULD BE \033[31muid|pass")
    print(f"    \033[34m───────────────────────────────────────────────────────────────\033[0m")
    file_path = input(f"     \033[33mPATH : {reset}").strip()
    print(f"    \033[34m───────────────────────────────────────────────────────────────\033[0m")

    refresh_token_function(file_path, account_file, extract_type)


def refresh_token_function(accounts_file, token_output_path, extract_type):
    """Process accounts and refresh tokens concurrently (overwrite mode)."""
    refreshed_lines = []
    success_count = []

    try:
        with open(accounts_file, 'r', encoding='utf-8') as file:
            accounts = [line.strip() for line in file if '|' in line.strip()]

        if not accounts:
            print(f"No valid accounts found in {accounts_file}.")
            return

        def process_account(line):
            parts = line.split('|')
            if len(parts) < 3 : 
                return None  # malformed line

            uid, pw, old_token, old_session, old_machine= parts

            # only refresh token (keep old session/machine/secret/ua)
            token, _, _, _ = refresh_token(uid, pw,old_machine)
            if token is None:
                print(f"[{uid}] Failed to refresh token")
                return None

            # build new line (only token replaced)
            new_line = f"{uid}|{pw}|{token}|{old_session}|{old_machine}\n"
            success_count.append((uid))
            print(f"     \033[31m {uid}{reset}  {RED} ---> {reset} Token refreshed ✅")
            return new_line

        with ThreadPoolExecutor(max_workers=5) as executor:
            results = list(executor.map(process_account, accounts))

        # collect only successful ones
        refreshed_lines = [line for line in results if line is not None]

        # append to file (instead of overwriting)
        with open(token_output_path, 'a', encoding='utf-8') as f_out:
            f_out.writelines(refreshed_lines)

        print(f"    \033[34m───────────────────────────────────────────────────────────────\033[0m")
        print(f"     \033[1;34m[SUCCESS]\033[0m : {len(success_count)} {extract_type}(s) successfully refreshed.")
        print(f"    \033[34m───────────────────────────────────────────────────────────────\033[0m")

    except FileNotFoundError:
        print(f"File not found: {accounts_file}")
        return

def fetch_account_info(file_options):
    """
    Fetch account info and associated pages from a file with 7-field token format:
    uid|pw|token|session_key|machine_id|secret|ua_bgraph
    """
    clear_screen()
    print(f"     {yellow}CHOOSE WHICH FILE YOU WANT TO CHECK:")
    print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
    for key, value in file_options.items():
        print(f"     {red}[{key}] {yellow}{value.split('/')[-1]}")
    print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")

    try:
        file_choice = int(input(f"  {red}Choose: "))
    except ValueError:
        print("Please enter a valid number.")
        return

    accounts_file = file_options.get(file_choice)
    if not accounts_file:
        print("Invalid choice. Exiting.")
        return

    try:
        with open(accounts_file, 'r') as file:
            accounts = [line.strip() for line in file if line.strip()]

        for account_line in accounts:
            parts = account_line.split('|')
            if len(parts) < 3:
                print(f"[WARNING] Malformed line, skipping: {account_line}")
                continue

            uid, pw, token, session_key, machine_id, secret, ua_bgraph = parts

            # Fetch account info
            account_info = get_account_info(token)
            account_name = account_info.get('name') if account_info and 'name' in account_info else 'No name available'
            print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
            if account_info:
                print(f"     {yellow}ACCOUNT NAME {red}: {green}{account_name} (UID: {uid})")
            else:
                print(f"     {yellow}FAILED TO FETCH ACCOUNT INFORMATION ! {white}= {red}{uid}")
                continue  # skip page fetching if account info failed

            # Fetch pages
            pages = extract_fb_pages(token, ua_bgraph)
            if pages and isinstance(pages, list) and len(pages) > 0:
                print(f"\n          {yellow}PAGES ASSOCIATED WITH {white}: {red}{account_name}")
                for page in pages:
                    page_name = page.get('name', 'No name available')
                    page_id = page.get('id', 'No ID')
                    print(f"       👉 {yellow}{page_name} {white}= {green}PAGE ID: {red}{page_id}")
                print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
            else:
                print(f"     {red}NO PAGES ASSOCIATED WITH THIS ACCOUNT !")
                print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")

    except FileNotFoundError:
        print(f"File not found: {accounts_file}")
    except Exception as e:
        print(f"[ERROR] {str(e)}")


def get_account_info(token):
    url = 'https://graph.facebook.com/v18.0/me'
    headers = {
        'Authorization': f'Bearer {token}'
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            return response.json()
        else:
            return None
    except Exception as e:
        print(f"[ERROR] Error fetching account info: {str(e)}")
        return None

# File options mapping
file_options = {
    1: "/sdcard/boostphere/FRAACCOUNT.txt",
    2: "/sdcard/boostphere/FRAPAGES.txt",
    3: "/sdcard/boostphere/RPWACCOUNT.txt",
    4: "/sdcard/boostphere/RPWPAGES.txt"
}

def extract_fb_pages(token, ua_bgraph=None):
    """
    Extract pages associated with a Facebook account.
    Returns a list of pages, each page is a dict with 'name' and 'id'.
    """
    url = "https://graph.facebook.com/v18.0/me/accounts"
    params = {
        "fields": "name,id",  # ensure name and id are returned
        "access_token": token
    }
    headers = {"User-Agent": user_agint} if ua_bgraph else {}

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        data = response.json()
        pages = data.get("data", [])
        # Ensure each page has name and id keys
        valid_pages = []
        for p in pages:
            page_name = p.get('name', 'No name available')
            page_id = p.get('id', 'No ID')
            valid_pages.append({'name': page_name, 'id': page_id})
        return valid_pages
    except Exception as e:
        print(f"[ERROR] Error fetching pages: {str(e)}")
        return []

def check_ua_line(line, retries=2):
    """
    Check if a token + UA combo is valid.
    Returns: status string ("UA Safe", "Token Expired", "Token Invalid", "Request Failed")
    """
    parts = line.strip().split('|')
    if len(parts) < 3:
        return "Malformed"

    uid, pw, token, session_key, machine_id, secret, ua = parts

    url = f"https://graph.facebook.com/v20.0/me?access_token={token}"
    headers = {"User-Agent": ua}

    for attempt in range(retries + 1):
        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if "id" in data:
                    return "UA Safe"  # Token works with this UA
            elif response.status_code == 400 or response.status_code == 401:
                data = response.json()
                err = data.get("error", {})
                code = err.get("code")
                subcode = err.get("error_subcode")
                # Identify expired or checkpoint tokens
                if code == 102:
                    return "Token Expired"
                elif code == 368 or code == 190:
                    return "Token Invalid"
            else:
                return "Request Failed"
        except requests.RequestException:
            if attempt < retries:
                time.sleep(1)
                continue
            return "Request Failed"
    return "Request Failed"


def check_ua_file(file_path):
    """
    Check all accounts in a file for UA + token validity.
    Saves only valid UA/token combos back to file.
    """
    valid_lines = []
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    for line in lines:
        status = check_ua_line(line)
        parts = line.strip().split('|')
        uid = parts[0] if len(parts) >= 1 else "Unknown"
        print("───────────────────────────────────────────────")
        if status == "UA Safe":
            print(f"✅ ACCOUNT {uid}: UA safe / token works")
            valid_lines.append(line.strip())
        elif status == "Token Expired":
            print(f"⚠️ ACCOUNT {uid}: Token expired / needs refresh")
        elif status == "Token Invalid":
            print(f"❌ ACCOUNT {uid}: Token invalid / disabled")
        elif status == "Malformed":
            print(f"❌ ACCOUNT {uid}: Malformed line / skipped")
        else:
            print(f"⚠️ ACCOUNT {uid}: Request failed / retry later")

    # Save only UA-safe lines back
    with open(file_path, 'w', encoding='utf-8') as f:
        for line in valid_lines:
            f.write(line + "\n")
    print(f"\nCheck complete. {len(valid_lines)} UA-safe accounts saved back.")

def token_validation():
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt"
    }
    clear_screen()
    print_overview()
    print(f"""     {white}CHOOSE ACCOUNT TO CHECK: 
     {blue}[1] {green}FRA ACCOUNT 
     {blue}[2] {green}FRA PAGES
     {blue}[3] {green}RPW ACCOUNT
     {blue}[4] {green}RPW PAGES
     {red}[0]  {red} EXIT 
    {blue}───────────────────────────────────────────────────────────────\033[0m""")  
    try:
        choice = int(input(f"     Enter your choice: "))
    except ValueError:
        print("Invalid input. Exiting...")
        return

    if choice == 0:
        print("Exiting...")
        return
    elif choice not in file_options:
        print("Invalid choice. Exiting...")
        return

    file_path = file_options[choice]
    print(f"     {blue}COPY THIS /sdcard/boostphere/_invalid.txt{reset}")
    # Ask for custom invalid tokens path
    invalid_file_path = input("    Enter full path for invalid tokens file : ").strip()
    if not invalid_file_path:
        # default fallback
        base_dir, base_name = os.path.split(file_path)
        invalid_file_path = os.path.join(base_dir, f"_{base_name.split('.')[0]}_invalid.txt")

    # Ensure folder exists
    invalid_dir = os.path.dirname(invalid_file_path)
    if invalid_dir and not os.path.exists(invalid_dir):
        os.makedirs(invalid_dir, exist_ok=True)

    # Read tokens
    if not os.path.exists(file_path):
        print(f"{red}File not found: {file_path}")
        return

    with open(file_path, 'r', encoding='utf-8') as file:
        lines = file.readlines()

    valid_tokens = []
    invalid_tokens = []

    for line in lines:
        parts = line.strip().split('|')
        if len(parts) < 3:
            print(f"{red}Malformed line, skipping: {line.strip()}")
            invalid_tokens.append(line.strip())
            continue

        uid = parts[0]
        status = val_status(line)

        print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
        if status == "Alive":
            valid_tokens.append(line.strip())
            print(f"     {green}ACCOUNT ─────> {blue}{uid} {white}= {yellow}IS VALID")
        else:
            invalid_tokens.append(line.strip())
            print(f"     {red}ACCOUNT ─────> {blue}{uid} {white}= {yellow}{status} - MOVED TO INVALID")

    # Save valid tokens
    with open(file_path, 'w', encoding='utf-8') as file:
        for token_line in valid_tokens:
            file.write(token_line + "\n")

    # Save invalid tokens to custom path
    with open(invalid_file_path, 'a', encoding='utf-8') as file:
        for token_line in invalid_tokens:
            file.write(token_line + "\n")

    print(f"{green}Check complete. Valid tokens remain in {file_path}")
    print(f"{red}Invalid tokens moved to {invalid_file_path}")

def shuffle_accounts_ui():
    """Shuffle accounts in a text file with the same UI style as perform_reaction_fastes."""
    clear_screen()
    print_overview()  # show your standard logo at the top
    # Step 1: Ask the user which file to shuffle
    file_options = {
        1: "/sdcard/boostphere/FRAACCOUNT.txt",
        2: "/sdcard/boostphere/FRAPAGES.txt",
        3: "/sdcard/boostphere/RPWACCOUNT.txt",
        4: "/sdcard/boostphere/RPWPAGES.txt",
        5: "/sdcard/boostphere/id.txt"  # optional default token file
    }

    print(f"""     {white}CHOOSE FILE TO SHUFFLE: 
     {blue}[1] {green}FRA ACCOUNT 
     {blue}[2] {green}FRA PAGES
     {blue}[3] {green}RPW ACCOUNT
     {blue}[4] {green}RPW PAGES
     {blue}[5] {green}ID TXT
     {red}[0]  {red} EXIT 
    {blue}───────────────────────────────────────────────────────────────\033[0m""")  

    try:
        file_choice = int(input(f"    {green}Choose:  "))
        print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
        if file_choice == 0:
            return
        if file_choice not in file_options:
            print("Invalid choice.")
            return
        file_path = file_options[file_choice]
    except ValueError:
        print("Please enter a valid number.")
        return

    # Step 2: Load the file
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"File not found: {file_path}")
        return
    except Exception as e:
        print(f"Error loading file: {e}")
        return

    if not lines:
        print(f"No lines found in {file_path}.")
        return

    # Step 3: Shuffle
    random.shuffle(lines)

    # Step 4: Save back
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.writelines(line + "\n" for line in lines)
        print(f"{green}Shuffling done! File saved: {yellow}{file_path}")
    except Exception as e:
        print(f"{red}Error saving shuffled file: {e}")

    print(f"{blue}───────────────────────────────────────────────────────────────\033[0m")

def print_overview():
    logo()
    reset = "\033[0m"
    """Show stored accounts & pages overview."""
    # Make sure files exist
    for path in ['/sdcard/boostphere/FRAACCOUNT.txt',
                 '/sdcard/boostphere/FRAPAGES.txt',
                 '/sdcard/boostphere/RPWACCOUNT.txt',
                 '/sdcard/boostphere/RPWPAGES.txt']:
        open(path, 'a').close()

    # Count accounts and pages
    total_accounts, total_pages = count_tokens('/sdcard/boostphere/FRAACCOUNT.txt',
                                               '/sdcard/boostphere/FRAPAGES.txt')
    total_account_rpw, total_pages_rpw = count_tokens('/sdcard/boostphere/RPWACCOUNT.txt',
                                                      '/sdcard/boostphere/RPWPAGES.txt')

    print(f"""
      {blue}──────────────────────────────────────────────────────────────{reset}
                 {blue}OVERVIEW OF STORED ACCOUNT & PAGES💫{reset}
          
                            {red}FRA ACCOUNT{reset} : {yellow}{total_accounts}{reset}
                            {red}FRA PAGES{reset}   : {yellow}{total_pages}{reset}
                            {red}RPW ACCOUNT{reset} : {yellow}{total_account_rpw}{reset}
                            {red}RPW PAGES{reset}   : {yellow}{total_pages_rpw}{reset}
      {blue}──────────────────────────────────────────────────────────────{reset}
    """)

def clear_text_files():
    """
    Clear the contents of specified text files based on user choice.
    """
    clear_screen()  # Assuming clear_screen is defined elsewhere
    print_overview()         # Assuming jovan is defined elsewhere

    # Dictionary of file paths for resetting
    file_paths = {
        "1": "/sdcard/boostphere/FRAACCOUNT.txt",
        "2": "/sdcard/boostphere/FRAPAGES.txt",
        "3": "/sdcard/boostphere/RPWACCOUNT.txt",
        "4": "/sdcard/boostphere/RPWPAGES.txt"
    }

    print(f"     {blue}Choose File To Reset:")
    print(f"     {yellow}[01]  {blue}FRA ACCOUNT")
    print(f"     {yellow}[02]  {blue}FRA PAGES")
    print(f"     {yellow}[03]  {blue}RPW ACCOUNT")
    print(f"     {yellow}[04]  {blue}RPW PAGES")
    print(f"     {yellow}[05]  {blue}All files")
    print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")

    user_choice = input(f"    {red}Enter your choice: ").strip()

    # Clear all files if option 5 is selected
    if user_choice == '5':
        for file_path in file_paths.values():
            try:
                with open(file_path, 'w') as file:
                    file.truncate(0)  # Clear the file content
                print(f"Successfully cleared: {file_path}")
            except Exception as e:
                print(f"Error clearing {file_path}: {str(e)}")
        return

    # Handle clearing a single file based on the user's choice
    selected_file = file_paths.get(user_choice)
    if selected_file:
        try:
            with open(selected_file, 'w') as file:
                file.truncate(0)  # Clear the file content
            print(f"Successfully cleared: {selected_file}")
        except Exception as e:
            print(f"Error clearing {selected_file}: {str(e)}")
    else:
        print("Invalid choice. Please enter a valid number.")


def transfer_file_content():
    while True:
        print(f"     {white}CHOOSE FILE TO TRANSFER{reset}")
        print(f"     {yellow}[1]  {blue}FRA ACCOUNT{reset}")
        print(f"     {yellow}[2]  {blue}FRA PAGES{reset}")
        print(f"     {yellow}[3]  {blue}RPA ACCOUNT{reset}")
        print(f"     {yellow}[4]  {blue}RPA PAGES{reset}")
        print(f"     {yellow}[0]  {blue}EXIT{reset}")
        try:
            source_choice = int(input("Enter your choice: "))
        except ValueError:
            print("Invalid input. Try again.")
            continue

        if source_choice == 0:
            return main()
        if source_choice not in file_options:
            print("Invalid option. Try again.")
            continue

        source_file = file_options[source_choice]
        if not os.path.exists(source_file):
            print(f"File not found: {source_file}")
            continue

        # now choose destination
        while True:
            print("""
            CHOOSE DESTINATION FILE:
            [1] FRA ACCOUNT
            [2] FRA PAGES
            [3] RPW ACCOUNT
            [4] RPW PAGES
            [0] CANCEL
            """)
            try:
                dest_choice = int(input("Enter destination: "))
            except ValueError:
                print("Invalid input. Try again.")
                continue

            if dest_choice == 0:
                main()
            if dest_choice not in file_options:
                print("Invalid option. Try again.")
                continue

            dest_file = file_options[dest_choice]

            # prevent transferring into same file
            if source_file == dest_file:
                print("Source and destination are the same! Choose different files.")
                continue

            # transfer (append all source lines to destination)
            with open(source_file, "r", encoding="utf-8") as src:
                lines = src.readlines()

            with open(dest_file, "a", encoding="utf-8") as dst:
                dst.writelines(lines)

            # clear source file
            open(source_file, "w", encoding="utf-8").close()

            print(f"✅ Transferred {len(lines)} lines from {os.path.basename(source_file)} → {os.path.basename(dest_file)}")
            return

def remove_duplicates():
    clear_screen()
    print_overview()
    file_paths = {
        "1": "/sdcard/boostphere/FRAACCOUNT.txt",
        "2": "/sdcard/boostphere/FRAPAGES.txt",
        "3": "/sdcard/boostphere/RPWACCOUNT.txt",
        "4": "/sdcard/boostphere/RPWPAGES.txt"
    }
    
    print(f"     {red}Choose which file to remove duplicates from:")
    print(f"     {yellow}[1]  {blue}FRA ACCOUNT")
    print(f"     {yellow}[2]  {blue}FRA PAGES")
    print(f"     {yellow}[3]  {blue}RPW ACCOUNT")
    print(f"     {yellow}[4]  {blue}RPW PAGES")
    print(f"    {blue}───────────────────────────────────────────────────────────────\033[0m")
    choice = input(f"     {white}Enter your choice: ").strip()
    
    if choice not in file_paths:
        print("Invalid choice. Please try again.")
        return
    
    file_path = file_paths[choice]
    
    try:
        with open(file_path, 'r') as file:
            lines = file.readlines()
        
        seen_uids = set()  # To store unique uids
        unique_lines = []

        for line in lines:
            # Split the line into 'uid' and 'password'
            if '|' in line:
                uid, password = line.split('|', 1)  # Split only at the first '|'
                if uid not in seen_uids:
                    unique_lines.append(line)  # Keep the line if 'uid' is unique
                    seen_uids.add(uid)  # Add the 'uid' to the set
        
        # Write the unique lines back to the file
        with open(file_path, 'w') as file:
            file.writelines(unique_lines)
        
        print(f"     {green}Successfully removed duplicates from: {file_path}")
    
    except Exception as e:
        print(f"Error processing {file_path}: {str(e)}")


import os
import random
import time
import requests

import os
import random
import time
import requests

BASE_URL = "https://b-graph.facebook.com"
DIRECTORY = r"C:\Users\ADMIN\Pictures\new"  # Your photos folder

# Load tokens

# Fetch fb_dtsg for a token
def fetch_fb_dtsg(token, ua):
    try:
        headers = {"User-Agent": ua}
        resp = requests.get(f"{BASE_URL}/me?access_token={token}", headers=headers).json()
        fb_dtsg = resp.get("fb_dtsg")  # Some tokens include fb_dtsg in the response
        return fb_dtsg
    except Exception as e:
        print(f"Failed to fetch fb_dtsg: {e}")
        return None

# Upload profile picture via b-graph
def upload_profile_picture(token, ua, file_path, fb_dtsg=None, bio=None, location=None):
    try:
        with open(file_path, 'rb') as f:
            files = {'source': f}
            data = {"access_token": token, "profile": 1}
            if fb_dtsg:
                data["fb_dtsg"] = fb_dtsg
            if bio:
                data["about"] = bio
            if location:
                data["location"] = location
            headers = {"User-Agent": ua}
            url = f"{BASE_URL}/me/photos"
            resp = requests.post(url, files=files, data=data, headers=headers).json()
            return resp
    except Exception as e:
        return {"error": str(e)}

# Main function
def start():
    token_file_path = input("Enter the path to your token file: ").strip()
    tokens = load_tokens(token_file_path)
    if not tokens:
        print("No valid tokens found.")
        return

    if not os.path.exists(DIRECTORY):
        print(f"Directory not found: {DIRECTORY}")
        return

    photos = os.listdir(DIRECTORY)
    if not photos:
        print(f"No photos found in {DIRECTORY}")
        return

    for t in tokens:
        fb_dtsg = fetch_fb_dtsg(t["token"], t["ua"])
        photo_file = os.path.join(DIRECTORY, random.choice(photos))
        result = upload_profile_picture(t["token"], t["ua"], photo_file, fb_dtsg=fb_dtsg)
        if "error" in result:
            print(f"❌ Failed for {t['uid']}: {result['error']}")
        elif "id" in result:
            print(f"✅ Uploaded profile picture for {t['uid']} - Photo ID: {result['id']}")
        else:
            print(f"❌ Unknown failure for {t['uid']}: {result}")
        time.sleep(2)  # avoid rate limits

def main():
    # Softer ANSI colors
    blue = "\033[34m"     # dark blue
    red = "\033[31m"      # dark red
    yellow = "\033[33m"   # dark yellow
    green = "\033[32m"    # green
    reset = "\033[0m"

    while True:
    
        # Make sure files exist
        for path in ['/sdcard/boostphere/FRAACCOUNT.txt',
                     '/sdcard/boostphere/FRAPAGES.txt',
                     '/sdcard/boostphere/RPWACCOUNT.txt',
                     '/sdcard/boostphere/RPWPAGES.txt']:
            open(path, 'a').close()

        # Count accounts and pages
        total_accounts, total_pages = count_tokens('/sdcard/boostphere/FRAACCOUNT.txt',
                                                   '/sdcard/boostphere/FRAPAGES.txt')
        total_account_rpw, total_pages_rpw = count_tokens('/sdcard/boostphere/RPWACCOUNT.txt',
                                                          '/sdcard/boostphere/RPWPAGES.txt')
        logo()
        print(f"""
      {blue}──────────────────────────────────────────────────────────────{reset}
                 {blue}OVERVIEW OF STORED ACCOUNT & PAGES💫{reset}
          
                            {red}FRA ACCOUNT{reset} : {yellow}{total_accounts}{reset}
                            {red}FRA PAGES{reset}   : {yellow}{total_pages}{reset}
                            {red}RPW ACCOUNT{reset} : {yellow}{total_account_rpw}{reset}
                            {red}RPW PAGES{reset}   : {yellow}{total_pages_rpw}{reset}
      {blue}──────────────────────────────────────────────────────────────{reset}
                           {blue}Services We Offer✨{reset}

      {WHITE}[ 01 ]{reset} {blue}EXTRACTION{reset}                    {yellow}- [PAGE & ACCOUNT]{reset}
      {WHITE}[ 02 ]{reset} {blue}REACT TO POST{reset}                 {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 03 ]{reset} {blue}REACT TO POST RANDOM{reset}          {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 04 ]{reset} {blue}AUTO COMMENT{reset}                  {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 05 ]{reset} {blue}COMMENT REPLY{reset}                 {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 06 ]{reset} {blue}COMMENT REACT{reset}                 {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 07 ]{reset} {blue}AUTO FOLLOW{reset}                   {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 08 ]{reset} {blue}AUTO PAGE LIKES & FOLLOWERS{reset}   {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 09 ]{reset} {blue}AUTO GROUP JOIN{reset}               {yellow}- [ACCOUNT]{reset}
      {blue}──────────────────────────────────────────────────────────────{reset}
      {WHITE}[ 10 ]{reset} {blue}AUTO SHARE PUBLIC{reset}             {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 11 ]{reset} {blue}AUTO SHARE PRIVATE{reset}            {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 12 ]{reset} {blue}AUTO SHUFFLE TOKEN{reset}            {yellow}- [PAGE & ACCOUNT]{reset}
      {blue}──────────────────────────────────────────────────────────────{reset}
      {WHITE}[ 13 ]{reset} {blue}TOKEN VALIDATION{reset}              {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 14 ]{reset} {blue}TOKEN REFRESHER{reset}               {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 15 ]{reset} {blue}ACCOUNT CHECKER{reset}               {yellow}- [ACCOUNT]{reset}
      {WHITE}[ 16 ]{reset} {RED}RESET TOOL{reset}                    
      {WHITE}[ 17 ]{reset} {blue}TRANSFER ACCOUNT{reset}              {yellow}- [PAGE & ACCOUNT]{reset}
      {WHITE}[ 18 ]{reset} {blue}REMOVE DUPLICATE ACCOUNT{reset}      {yellow}- [PAGE & ACCOUNT]{reset}
      {WHITE}[ 19 ]{reset} {blue}AUTO FOLLOW USING PAGE{reset}        {yellow}- [PAGE]{reset}
      {WHITE}[ 20 ]{reset} {blue}AUTO REACT USING PAGE{reset}         {yellow}- [PAGE]{reset}
      {WHITE}[ 20 ]{reset} {RED}EXIT TOOL{reset} 
      {blue}──────────────────────────────────────────────────────────────{reset}
        """)

        choice = input("CHOICE: ").strip()

        # Execute choice
        if choice == '1':
            Extract_Account()
        elif choice == '2':
            Perform_reactionV2()
        elif choice == '3':
            Perform_random_reaction()
        elif choice == '4':
            comment_function()
        elif choice == '5':
            comment_reply()
        elif choice == '6':
            comment_react()
        elif choice == '7':
            perform_auto_follow_function()
        elif choice == '8':
            like_facebook_page_function()
        elif choice == '9':
            perform_group_join()
        elif choice == '10':
            perform_share_public()
        elif choice == '11':
            perform_share_private()
        elif choice == '12':
            shuffle_accounts_ui()
        elif choice == '13':
            token_validation()
        elif choice == '14':
            refresh_token_extraction()
        elif choice == '15':
            fetch_account_info(file_options)
        elif choice == '16':
            clear_text_files()
        elif choice == '17':
            transfer_file_content()
        elif choice == '18':
            remove_duplicates()
        elif choice == '19':
            perform_auto_follow_for_page()
        elif choice == '20':
            perform_reaction_pages()
        elif choice == '21':
            print("Exiting...")
            break
        else:
            print(f"{reset}Invalid choice.")

        input("\nPress ENTER to return to menu...")

if __name__ == "__main__":
    main()
