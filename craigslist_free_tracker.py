#!/usr/bin/env python3
import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time
import json
import os

# Email ayarları
SENDER_EMAIL = "gurkan.kalemler@gmail.com"
RECEIVER_EMAIL = "gurkan.kalemler@gmail.com"
APP_PASSWORD = "ekljIgtugvumdxxh"

# Görülen ilanlar dosyası
SEEN_FILE = 'seen_craigslist.json'

# Arama kategorileri
CATEGORIES = {
    'rv': 'https://atlanta.craigslist.org/search/rva?query=free&sort=date',
    'boat': 'https://atlanta.craigslist.org/search/boa?query=free&sort=date',
    'car': 'https://atlanta.craigslist.org/search/cta?query=free&sort=date',
    'motorcycle': 'https://atlanta.craigslist.org/search/mca?query=free&sort=date',
    'free_stuff': 'https://atlanta.craigslist.org/search/zip?sort=date',
}

# Gerçek bedava kelimeler
GOOD_KEYWORDS = ['free', 'giveaway', 'take', 'jet ski', 'jetski', 'camper', 
                 'trailer', 'boat', 'car', 'truck', 'motorcycle', 'atv', 
                 'furniture', 'sofa', 'mattress', 'table', 'chair']

# YASAK kelimeler (tuzaklar!)
BAD_KEYWORDS = ['rental', 'rent', 'lease', 'booking', 'reservation',
                'delivery', 'shipping', 'cancellation', 'trial',
                'consultation', 'estimate', 'quote', 'by the day',
                'by the week', 'per day', 'per week', 'hourly', 'daily']

def load_seen_listings():
    """Daha önce görülen ilanları yükle"""
    if os.path.exists(SEEN_FILE):
        try:
            with open(SEEN_FILE, 'r') as f:
                return set(json.load(f))
        except:
            return set()
    return set()

def save_seen_listings(seen):
    """Görülen ilanları kaydet"""
    try:
        with open(SEEN_FILE, 'w') as f:
            json.dump(list(seen), f)
    except Exception as e:
        print(f"⚠️ Kayıt hatası: {e}")

def send_email(subject, body):
    """Email gönder"""
    try:
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = RECEIVER_EMAIL
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'html'))
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(msg)
        server.quit()
        
        print(f"✅ Email gönderildi: {subject}")
        return True
    except Exception as e:
        print(f"❌ Email hatası: {e}")
        return False

def is_real_free(title):
    """Gerçekten bedava mı yoksa tuzak mı?"""
    title_lower = title.lower()
    
    # YASAK kelime varsa = TUZAK!
    for bad in BAD_KEYWORDS:
        if bad in title_lower:
            print(f"⚠️ Tuzak bulundu: '{bad}' -> {title}")
            return False
    
    # İyi kelime varsa = GERÇEK!
    for good in GOOD_KEYWORDS:
        if good in title_lower:
            return True
    
    return False

def scrape_craigslist(category_name, url, seen_listings):
    """Craigslist'ten bedava ilanları çek"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        listings = soup.find_all('li', class_='cl-static-search-result')
        
        found_items = []
        
        for listing in listings[:10]:  # İlk 10 ilan
            try:
                title_tag = listing.find('div', class_='title')
                if not title_tag:
                    continue
                    
                title = title_tag.text.strip()
                link_tag = listing.find('a')
                link = link_tag['href'] if link_tag else ''
                full_link = link if link.startswith('http') else f'https://atlanta.craigslist.org{link}'
                
                # DAHA ÖNCE GÖRÜLMÜŞ MÜ?
                if full_link in seen_listings:
                    continue
                
                # Fiyat kontrolü
                price_tag = listing.find('div', class_='price')
                price = price_tag.text.strip() if price_tag else '$0'
                
                # Sadece $0 veya fiyat etiketi olmayanları al
                if price == '$0' or not price_tag:
                    # GERÇEK BEDAVA MI?
                    if is_real_free(title):
                        found_items.append({
                            'title': title,
                            'link': full_link,
                            'category': category_name,
                            'price': price
                        })
                        print(f"✅ YENİ bedava: {title}")
                    
            except Exception as e:
                print(f"⚠️ İlan parse hatası: {e}")
                continue
        
        return found_items
        
    except Exception as e:
        print(f"❌ Scrape hatası ({category_name}): {e}")
        return []

def main():
    print("🔍 Craigslist Atlanta taranıyor...")
    
    # Görülen ilanları yükle
    seen_listings = load_seen_listings()
    print(f"📋 Daha önce {len(seen_listings)} ilan görüldü")
    
    all_findings = []
    
    for category_name, url in CATEGORIES.items():
        print(f"\n📂 Kategori: {category_name}")
        items = scrape_craigslist(category_name, url, seen_listings)
        all_findings.extend(items)
        time.sleep(2)  # Rate limiting
    
    if all_findings:
        print(f"\n🎉 {len(all_findings)} YENİ BEDAVA İLAN BULUNDU!")
        
        # Email içeriği
        email_body = f"""
        <html>
        <body>
        <h2>🎉 Craigslist Atlanta - YENİ BEDAVA İLANLAR!</h2>
        <p><strong>{len(all_findings)} adet YENİ bedava ilan bulundu!</strong></p>
        <hr>
        """
        
        for item in all_findings:
            email_body += f"""
            <div style="margin-bottom: 20px; padding: 15px; border: 1px solid #ddd; border-radius: 5px;">
                <h3 style="color: #2ecc71;">🎁 {item['title']}</h3>
                <p><strong>Kategori:</strong> {item['category'].upper()}</p>
                <p><strong>Fiyat:</strong> {item['price']}</p>
                <p><a href="{item['link']}" style="background: #2ecc71; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">HEMEN AL! 🏃‍♂️</a></p>
            </div>
            """
            # Görüldü olarak işaretle
            seen_listings.add(item['link'])
        
        email_body += """
        </body>
        </html>
        """
        
        send_email(
            f"🎉 {len(all_findings)} YENİ BEDAVA İLAN - Craigslist Atlanta",
            email_body
        )
        
        # Görülen ilanları kaydet
        save_seen_listings(seen_listings)
        
        # Detayları göster
        for item in all_findings:
            print(f"\n🎁 {item['title']}")
            print(f"   📂 {item['category']}")
            print(f"   🔗 {item['link']}")
    else:
        print("\n😔 Yeni bedava ilan bulunamadı")

if __name__ == "__main__":
    # TEST EMAIL
    print("📧 Craigslist test email gönderiliyor...")
    test_body = """
    <html>
    <body>
    <h2>✅ CRAIGSLIST TRACKER TEST</h2>
    <p>Sistem çalışıyor! YENİ bedava ilan bulunca email gelecek!</p>
    <p>Tekrar eden ilanlar filtreleniyor!</p>
    </body>
    </html>
    """
    send_email("✅ Craigslist Tracker Test", test_body)
    
    # Normal çalışma
    main()
