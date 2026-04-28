#!/usr/bin/env python3
import requests
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time

# Email ayarları
SENDER_EMAIL = "gurkan.kalemler@gmail.com"
RECEIVER_EMAIL = "gurkan.kalemler@gmail.com"
APP_PASSWORD = "ekljIgtugvumdxxh"

# Arama kategorileri
CATEGORIES = {
    'rv': 'https://atlanta.craigslist.org/search/rva?query=free&sort=date',
    'boat': 'https://atlanta.craigslist.org/search/boa?query=free&sort=date',
    'car': 'https://atlanta.craigslist.org/search/cta?query=free&sort=date',
    'motorcycle': 'https://atlanta.craigslist.org/search/mca?query=free&sort=date',
    'free_stuff': 'https://atlanta.craigslist.org/search/zip?sort=date',
}

# İlgi çekici kelimeler
KEYWORDS = ['free', 'giveaway', 'take', 'jet ski', 'jetski', 'rv', 'camper', 
            'trailer', 'boat', 'car', 'truck', 'motorcycle', 'atv']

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

def scrape_craigslist(category_name, url):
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
        
        for listing in listings[:5]:  # İlk 5 ilan
            try:
                title_tag = listing.find('div', class_='title')
                if not title_tag:
                    continue
                    
                title = title_tag.text.strip()
                link_tag = listing.find('a')
                link = link_tag['href'] if link_tag else ''
                
                # Fiyat kontrolü
                price_tag = listing.find('div', class_='price')
                price = price_tag.text.strip() if price_tag else '$0'
                
                # Sadece $0 veya fiyat etiketi olmayanları al
                if price == '$0' or not price_tag:
                    # Kelime kontrolü
                    title_lower = title.lower()
                    if any(keyword in title_lower for keyword in KEYWORDS):
                        found_items.append({
                            'title': title,
                            'link': link if link.startswith('http') else f'https://atlanta.craigslist.org{link}',
                            'category': category_name,
                            'price': price
                        })
            except Exception as e:
                print(f"⚠️ İlan parse hatası: {e}")
                continue
        
        return found_items
        
    except Exception as e:
        print(f"❌ Scrape hatası ({category_name}): {e}")
        return []

def main():
    print("🔍 Craigslist Atlanta taranıyor...")
    
    all_findings = []
    
    for category_name, url in CATEGORIES.items():
        print(f"\n📂 Kategori: {category_name}")
        items = scrape_craigslist(category_name, url)
        all_findings.extend(items)
        time.sleep(2)  # Rate limiting
    
    if all_findings:
        print(f"\n🎉 {len(all_findings)} BEDAVA İLAN BULUNDU!")
        
        # Email içeriği
        email_body = f"""
        <html>
        <body>
        <h2>🎉 Craigslist Atlanta - BEDAVA İLANLAR!</h2>
        <p><strong>{len(all_findings)} adet bedava ilan bulundu!</strong></p>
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
        
        email_body += """
        </body>
        </html>
        """
        
        send_email(
            f"🎉 {len(all_findings)} BEDAVA İLAN - Craigslist Atlanta",
            email_body
        )
        
        # Detayları göster
        for item in all_findings:
            print(f"\n🎁 {item['title']}")
            print(f"   📂 {item['category']}")
            print(f"   🔗 {item['link']}")
    else:
        print("\n😔 Bedava ilan bulunamadı")

if __name__ == "__main__":
    # TEST EMAIL
    print("📧 Craigslist test email gönderiliyor...")
    test_body = """
    <html>
    <body>
    <h2>✅ CRAIGSLIST TRACKER TEST</h2>
    <p>Sistem çalışıyor! Bedava ilan bulunca email gelecek!</p>
    </body>
    </html>
    """
    send_email("✅ Craigslist Tracker Test", test_body)
    
    # Normal çalışma
    main()
