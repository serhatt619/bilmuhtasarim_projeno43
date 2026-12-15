# Build ve paketleme

Build sırasında kaynaklar indirilir. Windows ve Linux uygulamaları SQLite dosyasını yerel veri dizininde tutar. Android, Windows'taki dosyaya yerel ağ üzerinden erişir. İlk açılışta dağıtıma dahil edilen `src/assets/catalog.db` başlangıç kataloğunu sağlar. Özgün uygulama ikonu `src/assets/icon.png` konumundadır.

Önce ortamı `python -m venv .venv` ve `python -m pip install -r requirements-dev.txt` komutlarıyla hazırlayın. İkinci komutu etkinleştirilmiş ortamda çalıştırın. Flet 0.28.3, Flutter 3.29 serisini kullanır. Flutter 3.29.2'yi PATH'e ekleyin ve `flutter doctor -v` ile hedef araç zincirini doğrulayın.

## Windows x64

Windows üzerinde Visual Studio 2022 ve **Desktop development with C++** iş yükü gerekir. MSVC, CMake ve Windows SDK bileşenlerini yükleyin. Proje kökünde çalıştırın:

```powershell
.venv/Scripts/flet build windows --output build/windows
```

Dağıtım için `build/windows` içeriğini birlikte arşivleyin. EXE, yanındaki Flutter ve Python çalışma zamanı dosyalarıyla birlikte çalışır.

Bu çalışmada Flet Build başlangıç aşamasını geçemedi. Flutter indirmesi tamamlanmadı ve Visual Studio kurulumunda MSVC x64/x86 derleyicisi bulunmadı. Teslim edilen taşınabilir x64 paket, mevcut Flet masaüstü istemcisiyle PyInstaller 6.19.0 kullanılarak üretildi. Yeniden üretim:

```powershell
.venv/Scripts/python -m pip install pyinstaller==6.19.0
./scripts/package_windows.ps1 -Python .venv/Scripts/python.exe
```

Çıktı `build/windows-portable/Okiyici/Okiyici.exe` ve yanındaki `_internal` klasörüdür. İkisini birlikte taşıyın, katalog lisansı için `data/README.md` dosyasını arşive ekleyin. Güncel teslim arşivi `Okiyici-1.4.1-Windows-x64.zip` dosyasıdır.

## Linux

Linux üzerinde, örneğin Ubuntu/Debian'da, Flutter derleme araçları ve GTK gerekir:

```bash
sudo apt-get install clang cmake ninja-build pkg-config libgtk-3-dev libstdc++-12-dev
.venv/bin/flet build linux --output build/linux
```

Hedef dağıtımda GTK 3 çalışma zamanı, libstdc++ ve paket tarafından kullanılan grafik kütüphaneleri bulunmalıdır. Gereken kütüphaneleri hedefte `ldd build/linux/okiyici` ile kontrol edin. Derlenen klasörün tamamını arşivleyin. Bu Windows ortamında genel amaçlı bir Linux dağıtımı bulunmadığından Linux paketi oluşturulamadı.

## Android APK

JDK 17, Flutter 3.29.2 ve Android SDK komut satırı araçlarını kurun. `JAVA_HOME` ve `ANDROID_HOME` değerlerini seçili JDK/SDK'ya yöneltin. Android derlemesinde `platform-tools`, `cmdline-tools;latest`, `build-tools;34.0.0`, API 31, 33, 34 ve 35 platformları, NDK `27.2.12479018` ve CMake `3.22.1` kullanıldı. Android SDK lisansları için `flutter doctor --android-licenses` çalıştırın.

```powershell
.venv/Scripts/python scripts/build_android.py --arch arm64-v8a x86_64 --output build/apk
```

Betik önce kamera uzantısının yerel wheel paketini hazırlar, sonra Flet Build'i çağırır. Kamera katmanı, Flutter 3.29.2'nin Gradle 8.7 araç zinciriyle uyumlu olacak şekilde `mobile_scanner 6.0.10` sürümüne sabitlenmiştir. Android modelini APK içinde tutmak için uzantının varsayılan gömülü ML Kit yapılandırmasını kullanın.

Uygulama kimliği `com.okiyici.app`, minimum Android API 23 ve hedef API 35. Kamera izni **Kamerayla okut** seçildiğinde gerekir. Android ağ izni Windows'taki ortak veritabanına TLS ile bağlanmak için kullanılır. `Okiyici-1.4.1-Android.apk` hem `arm64-v8a` hem `x86_64` içerir ve Android geliştirme anahtarıyla imzalanmıştır. APK, `adb install -r <apk-yolu>` ile kurulabilir.

Teslim edilen APK, Flet ile Python ve kamera uzantısı paketlendikten sonra Gradle 8.7, Android Gradle Plugin 8.3.1 ve Kotlin 1.9.24 kullanılarak derlendi. Bu Windows oturumunda Flutter eklentilerini yeniden oluşturmak için üretilen `build/flutter/windows` klasörü çalışma dizini dışına taşındı ve `build/flutter` içinde `flutter pub get --offline` çalıştırıldı. Ardından, aynı dizinde `flutter build apk --no-pub --target-platform android-arm64,android-x64` ile Android derlemesi tamamlandı.

[Flet paketleme kaynakları](https://flet.dev/docs/publish/) · [Flet 0.28.3 Android şablonu](https://github.com/flet-dev/flet-build-template/tree/0.28.3)

