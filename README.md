# Video Döküm

Windows ve Python 3.11+ için Türkçe konuşma dökümü. Kur.cmd bağımlılıkları kurar. Baslat.cmd yerel arayüzü açar. YouTube ses erişimi için Node.js veya Deno önerilir. İlk kullanımda Whisper small modeli indirilir. Python sunucusu yalnızca 127.0.0.1 adresini dinler.

YouTube bağlantısında önce Türkçe altyazı denenir. Altyazı yoksa ses indirilerek yerel CPU üzerinde çözümlenir. YouTube erişimi engellerse yerel dosya veya yapıştırılmış konuşma metni kullanılabilir. Video dosyalarında Türkçe TXT ve zamanlı SRT üretilir. Yapıştırılan metin biçimi korunarak TXT olarak indirilir. Geçici medya işlem bitince silinir. Çıktı tarayıcıdan indirilir.

## Chrome ile YouTube TXT

chrome://extensions sayfasında Geliştirici modu seçeneğini aç. Paketlenmemiş öğe yükle ile youtube-eklentisi klasörünü seç. YouTube videosunda açıklamayı genişlet, Transkripti göster seçeneğini aç, eklentiden TXT indir düğmesine bas. Eklenti paneldeki yüklü satırları okur.
