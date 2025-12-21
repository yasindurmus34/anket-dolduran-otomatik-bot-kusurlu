import time
import random
import logging
import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, 
    NoSuchElementException, 
    ElementClickInterceptedException,
    StaleElementReferenceException
)
from webdriver_manager.chrome import ChromeDriverManager

# --- 1. KONFİGÜRASYON VE AYARLAR ---
# Kodun sabitlerini burada tutuyoruz, değiştirmesi kolay olsun.
AYARLAR = {
    "url_login": "https://panel.roniapp.com/login",
    "kullanici_adi": "",
    "sifre": "",
    "bekleme_suresi": 25,  # Saniye
    "log_dosyasi": "bot_aktivite.log",
    "headless_mod": False, # Arkaplanda çalışsın mı?
}

# --- 2. LOGLAMA SİSTEMİ ---
# Print yerine profesyonel loglama kullanıyoruz.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] -> %(message)s",
    handlers=[
        logging.FileHandler(AYARLAR["log_dosyasi"], encoding='utf-8'),
        logging.StreamHandler()
    ]
)

# --- 3. GELİŞMİŞ CEVAP VERİTABANI ---
# Botun "Zekası" buradadır. Anahtar kelimelere göre rastgele seçebileceği tonla cevap var.
CEVAP_HAVUZU = {
    "fiyat": [
        "Merhabalar, fiyatlandırma politikamız projenin kapsamına göre değişmektedir. Standart paketlerimiz profilimizde mevcuttur.",
        "Selamlar, güncel fiyat listemizi size özel mesaj olarak iletiyorum. Detaylar ekteki dosyadadır.",
        "Fiyat konusunda yardımcı olabilirim. Hangi paketimizle ilgileniyorsunuz? (Bronz/Gümüş/Altın)",
        "Kampanyalı fiyatlarımız bu hafta sonuna kadar geçerlidir, kaçırmamanızı öneririm."
    ],
    "merhaba": [
        "Merhabalar! Size bugün nasıl yardımcı olabilirim?",
        "Selamlar, hoş geldiniz. Talebinizi detaylandırabilir misiniz?",
        "Merhaba, RoniApp destek hattına hoş geldiniz. Ben asistanınızım.",
        "İyi günler dilerim! Sorularınız için buradayım."
    ],
    "sorun": [
        "Yaşadığınız aksaklık için üzgünüz. Teknik ekibimize konuyu iletiyorum.",
        "Sorununuzu anladım. Çözüm için kayıt oluşturuldu, en kısa sürede dönüş yapacağız.",
        "Lütfen hatanın ekran görüntüsünü paylaşabilir misiniz? Daha hızlı yardımcı olabilirim.",
        "Teknik bir bakım çalışması olabilir, lütfen 10 dakika sonra tekrar deneyiniz."
    ],
    "tesekkur": [
        "Biz teşekkür ederiz, her zaman bekleriz!",
        "Rica ederim, görevimiz size yardımcı olmak.",
        "Memnuniyetiniz bizim için önemli. İyi çalışmalar dilerim.",
        "Ne demek, başka bir sorunuz olursa buradayım."
    ],
    "kargo": [
        "Siparişiniz hazırlanma aşamasındadır, kargo takibi yarın aktif olacaktır.",
        "Kargo firmalarındaki yoğunluk nedeniyle 1 günlük gecikme yaşanabilir.",
        "Teslimat adresinizi teyit edebilir misiniz?",
        "Ücretsiz kargo avantajımız devam etmektedir."
    ],
    "genel": [ # Hiçbir anahtar kelime uymazsa bunlar seçilir
        "Mesajınız sistemimize kaydedilmiştir. İlgili birim en kısa sürede dönüş yapacaktır.",
        "Talebiniz alınmıştır, yoğunluğa bağlı olarak dönüş süresi değişebilir.",
        "Bilgilendirme için teşekkürler, notlarımıza ekledik.",
        "Sizi anlıyorum, konuyla ilgileniyorum."
    ]
}

class InsanTaklidiYapanBot:
    def mesajlari_tara_ve_yanitla(self):
        """
        GÜNCELLENMİŞ VERSİYON: 'HTMLTableCellElement' hatasını çözer.
        """
        logging.info("Mesaj tarama servisi başlatıldı. Bot aktif.")
        
        while True:
            try:
                # Sayfanın en tepesine çık
                self.driver.execute_script("window.scrollTo(0, 0);")
                
                # --- DÜZELTME 1: XPath'i Özelleştirdik ---
                # Artık sadece içinde yazı geçen 'herhangi bir şeyi' değil,
                # Özellikle 'a' (link), 'button' (buton) veya 'span' etiketlerini arıyoruz.
                # Bu sayede tablo hücresini (td) yanlışlıkla seçmesini engelliyoruz.
                xpath_query = "(//a[contains(text(), 'Yanıtla') or contains(text(), 'Cevapla')] | //button[contains(text(), 'Yanıtla') or contains(text(), 'Cevapla')] | //span[contains(text(), 'Yanıtla') or contains(text(), 'Cevapla')])"
                
                try:
                    butonlar = self.wait.until(EC.presence_of_all_elements_located((By.XPATH, xpath_query)))
                except TimeoutException:
                    logging.info("📭 Yeni mesaj yok. Sayfa yenileniyor...")
                    self.rastgele_bekle(4, 6)
                    self.driver.refresh()
                    continue

                logging.info(f"🔔 {len(butonlar)} adet potansiyel mesaj bulundu.")

                # İlk butona odaklan
                hedef_buton = butonlar[0]
                
                # --- DÜZELTME 2: ActionChains (Mouse Hareketi) Kaldırıldı ---
                # Hata veren kısım burasıydı. Elementin boyutu yoksa mouse oraya gidemez.
                # Bunun yerine direkt JavaScript ile tıklıyoruz.
                
                logging.info("Hedef mesaja JavaScript ile tıklanıyor...")
                try:
                    # En garantili tıklama yöntemi (Görünmez olsa bile tıklar)
                    self.driver.execute_script("arguments[0].click();", hedef_buton)
                except Exception as click_err:
                    logging.warning(f"JS Tıklama başarısız oldu, normal tıklama deneniyor: {click_err}")
                    hedef_buton.click()

                logging.info("Mesaj detay penceresi açılıyor...")
                self.rastgele_bekle(2, 3)

                # --- Mesaj Okuma ve Cevaplama Kısmı (Aynı Kalıyor) ---
                try:
                    paragraflar = self.driver.find_elements(By.TAG_NAME, "p")
                    gelen_mesaj = " ".join([p.text for p in paragraflar if len(p.text) > 5])
                    if not gelen_mesaj: gelen_mesaj = "Görsel veya Boş İçerik"
                except:
                    gelen_mesaj = "HATA: Mesaj metni çekilemedi."

                logging.info(f"📩 OKUNAN MESAJ: {gelen_mesaj[:50]}...")

                verilecek_cevap = self.mesaj_analiz_motoru(gelen_mesaj)

                # Textarea bul ve yaz
                text_alani = self.wait.until(EC.presence_of_element_located((By.TAG_NAME, "textarea")))
                try:
                    text_alani.clear()
                except:
                    pass # Bazen clear hata verebilir, önemsiz.
                
                self.yavas_yaz(text_alani, verilecek_cevap)

                # Gönder Butonu
                gonder_btn = self.driver.find_element(By.XPATH, "//*[contains(text(), 'Gönder') or contains(text(), 'Send')]")
                self.rastgele_bekle(1, 2)
                self.driver.execute_script("arguments[0].click();", gonder_btn) # Gönder'e de JS ile tıkla, garanti olsun.
                
                logging.info(f"🚀 CEVAP GÖNDERİLDİ: {verilecek_cevap[:30]}...")

                self.rastgele_bekle(2, 3)
                self.driver.refresh()

            except Exception as e:
                logging.error(f"Döngü hatası (Retrying): {str(e)}")
                # Hata alınca hemen kapatma, sayfayı yenile ve devam et
                self.driver.refresh()
                time.sleep(5)
    def __init__(self):
        logging.info("Bot başlatılıyor... Sistem kontrolleri yapılıyor.")
        self.driver = self._tarayiciyi_hazirla()
        self.wait = WebDriverWait(self.driver, AYARLAR["bekleme_suresi"])
        self.action = ActionChains(self.driver)

    def _tarayiciyi_hazirla(self):
        """Tarayıcıyı anti-detect özellikleriyle başlatır."""
        chrome_options = Options()
        if AYARLAR["headless_mod"]:
            chrome_options.add_argument("--headless")
        
        # Bot olduğumuzu gizlemeye çalışan parametreler
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-notifications")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        return driver

    def yavas_yaz(self, element, metin):
        """
        Metni insan gibi harf harf, değişken hızlarla yazar.
        Bot yakalanma riskini %90 azaltır.
        """
        logging.info(f"Yazılıyor: '{metin[:15]}...'")
        for karakter in metin:
            element.send_keys(karakter)
            # Her harf arası rastgele 0.05 ile 0.2 saniye bekle
            time.sleep(random.uniform(0.05, 0.2))

    def rastgele_bekle(self, min_sn=1, max_sn=3):
        """İşlemler arası rastgele bekleme."""
        sure = random.uniform(min_sn, max_sn)
        logging.debug(f"{sure:.2f} saniye bekleniyor...")
        time.sleep(sure)

    def giris_yap(self):
        """Sisteme güvenli giriş yapar."""
        logging.info(f"Giriş sayfasına gidiliyor: {AYARLAR['url_login']}")
        self.driver.get(AYARLAR["url_login"])
        
        try:
            # Email Alanı
            logging.info("Kullanıcı bilgileri giriliyor...")
            email_box = self.wait.until(EC.visibility_of_element_located((By.NAME, "email")))
            self.yavas_yaz(email_box, AYARLAR["kullanici_adi"])
            
            self.rastgele_bekle(0.5, 1.5)

            # Şifre Alanı
            pass_box = self.driver.find_element(By.NAME, "password")
            self.yavas_yaz(pass_box, AYARLAR["sifre"])

            self.rastgele_bekle(0.5, 1.0)

            # Giriş Butonu (Enter tuşu simülasyonu ile daha doğal)
            pass_box.send_keys(Keys.RETURN)
            
            logging.info("Giriş isteği gönderildi, yönlendirme bekleniyor.")
            self.wait.until(EC.url_contains("dashboard"))
            logging.info("✅ Sisteme başarıyla giriş yapıldı.")

        except Exception as e:
            logging.error(f"Giriş sırasında kritik hata: {e}")
            self.kapat()

    def mesaj_analiz_motoru(self, mesaj):
        """
        Gelen mesajı analiz eder ve en uygun cevabı seçer.
        """
        mesaj_kucuk = mesaj.lower()
        
        # Kelime taraması yap
        for anahtar, cevaplar in CEVAP_HAVUZU.items():
            if anahtar in mesaj_kucuk:
                secilen = random.choice(cevaplar)
                logging.info(f"Anahtar kelime bulundu: '{anahtar}'. Cevap üretildi.")
                return secilen
        
        # Eşleşme yoksa genel cevap
        return random.choice(CEVAP_HAVUZU["genel"])

    def mesajlari_tara_ve_yanitla(self):
        """
        Ana döngü: Sürekli mesaj arar, bulur, analiz eder ve yanıtlar.
        """
        logging.info("Mesaj tarama servisi başlatıldı. Bot aktif.")
        
        while True:
            try:
                # Sayfanın en tepesine çık (Bazen elementler yukarıda kalır)
                self.driver.execute_script("window.scrollTo(0, 0);")
                
                # 1. Yanıtla Butonlarını Ara
                # XPath açıklaması: İçinde 'Yanıtla' veya 'Cevapla' geçen butonları bul.
                xpath_query = "//*[contains(text(), 'Yanıtla') or contains(text(), 'Cevapla') or contains(text(), 'Reply')]"
                
                try:
                    butonlar = self.wait.until(EC.presence_of_all_elements_located((By.XPATH, xpath_query)))
                except TimeoutException:
                    logging.info("📭 Yeni mesaj yok. Sayfa yenileniyor...")
                    self.rastgele_bekle(4, 6)
                    self.driver.refresh()
                    continue

                logging.info(f"🔔 {len(butonlar)} adet cevaplanmamış mesaj tespit edildi.")

                # İlk butona odaklan ve tıkla
                hedef_buton = butonlar[0]
                
                # Butona doğru yumuşak scroll yap (İnsan gibi)
                self.action.move_to_element(hedef_buton).perform()
                self.rastgele_bekle(0.5, 1.0)
                
                try:
                    hedef_buton.click()
                except ElementClickInterceptedException:
                    logging.warning("Butona tıklanamadı (önünde başka bir şey var), JS ile tıklanıyor.")
                    self.driver.execute_script("arguments[0].click();", hedef_buton)

                logging.info("Mesaj detay penceresi açılıyor...")
                self.rastgele_bekle(2, 3)

                # 2. Mesaj İçeriğini Oku
                # Buradaki selector'ı (By.TAG_NAME, 'p') sitene göre özelleştirmen gerekebilir.
                try:
                    # Sayfadaki tüm paragrafları al, genelde en uzun olan mesajdır veya belirli bir class'tır.
                    paragraflar = self.driver.find_elements(By.TAG_NAME, "p")
                    gelen_mesaj = " ".join([p.text for p in paragraflar if len(p.text) > 5])
                    
                    if not gelen_mesaj:
                        gelen_mesaj = "İçerik okunamadı [GÖRSEL/BOŞ]"
                except:
                    gelen_mesaj = "HATA: Mesaj metni çekilemedi."

                logging.info(f"📩 OKUNAN MESAJ: {gelen_mesaj[:50]}...")

                # 3. Analiz Et ve Cevap Üret
                verilecek_cevap = self.mesaj_analiz_motoru(gelen_mesaj)

                # 4. Cevabı Yaz
                text_alani = self.wait.until(EC.element_to_be_clickable((By.TAG_NAME, "textarea")))
                text_alani.clear()
                self.yavas_yaz(text_alani, verilecek_cevap)

                # 5. Gönder
                gonder_btn = self.driver.find_element(By.XPATH, "//*[contains(text(), 'Gönder') or contains(text(), 'Send')]")
                self.rastgele_bekle(1, 2)
                gonder_btn.click()
                
                logging.info(f"🚀 CEVAP GÖNDERİLDİ: {verilecek_cevap[:30]}...")

                # İşlem sonrası temizlik
                self.rastgele_bekle(2, 3)
                self.driver.refresh() # Bir sonrakine hazır ol

            except Exception as e:
                logging.error(f"Döngü içinde beklenmedik hata: {str(e)}")
                logging.info("Hata toleransı devrede: Sayfa yenilenip devam edilecek.")
                self.driver.refresh()
                time.sleep(5)

    def kapat(self):
        logging.info("Bot kapatılıyor. Geçmiş olsun.")
        self.driver.quit()
        exit()

# --- 4. ANA ÇALIŞTIRMA BLOĞU ---
if __name__ == "__main__":
    bot = None
    try:
        print("""
        =================================================
        RONIAPP OTOMASYON SİSTEMİ v2.4 (Enterprise Ed.)
        Geliştirici: Yasin
        Durum: Aktif
        Log Kaydı: bot_aktivite.log
        =================================================
        """)
        bot = InsanTaklidiYapanBot()
        bot.giris_yap()
        bot.mesajlari_tara_ve_yanitla()
        
    except KeyboardInterrupt:
        logging.warning("Kullanıcı tarafından manuel olarak durduruldu.")
    except Exception as e:
        logging.critical(f"Sistem çökmesi: {e}")
    finally:
        if bot:
            bot.kapat()