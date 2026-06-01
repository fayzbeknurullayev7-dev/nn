# Build & Run Guide

## 1. Backend (FastAPI)

Requires Python 3.11+.

```bash
cd backend
cp .env.example .env

# generate strong secrets
python -c "import secrets; print('JWT_SECRET_KEY=' + secrets.token_urlsafe(48))"
python -c "from cryptography.fernet import Fernet; print('ENCRYPTION_KEY=' + Fernet.generate_key().decode())"
# paste both into .env, then add at least one provider key (e.g. OPENAI_API_KEY)

python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify:
```bash
curl http://localhost:8000/health
# open http://localhost:8000/docs for interactive API docs
```

### Run with Ollama (fully local, no cloud key)
```bash
ollama serve
ollama pull llama3.1
# in .env: DEFAULT_PROVIDER=ollama  DEFAULT_MODEL=llama3.1
```

### Optional: live web search
Set `SERPER_API_KEY` in the environment to enable the Research agent's
`web_search` tool. Without it the tool degrades gracefully (no fabricated data).

---

## 2. Android APK

Requires Android Studio (Giraffe or newer) and JDK 17.

### Configure the backend URL
The app reads `AETHER_BASE_URL` (defaults to `http://10.0.2.2:8000`, which is the
host machine as seen from the Android emulator). To override, add to
`android/local.properties`:
```
AETHER_BASE_URL=http://192.168.1.50:8000
```
> `10.0.2.2` = emulator → host. For a physical device use your machine's LAN IP
> and make sure the device and computer are on the same network.

### Generate the Gradle wrapper (first time)
The wrapper binary is not committed. Either open the project in Android Studio
(it sets the wrapper up automatically) or run:
```bash
cd android
gradle wrapper --gradle-version 8.9
```

### Build a debug APK
```bash
cd android
./gradlew assembleDebug
# output: app/build/outputs/apk/debug/app-debug.apk
```

Install on a connected device/emulator:
```bash
./gradlew installDebug
# or
adb install app/build/outputs/apk/debug/app-debug.apk
```

### Build a release APK (signed)
1. Create a keystore:
   ```bash
   keytool -genkey -v -keystore aether-release.jks \
     -keyalg RSA -keysize 2048 -validity 10000 -alias aether
   ```
2. Add to `android/keystore.properties` (git-ignored):
   ```
   storeFile=../aether-release.jks
   storePassword=…
   keyAlias=aether
   keyPassword=…
   ```
3. Wire `signingConfigs` into `app/build.gradle.kts` (reading the properties),
   then:
   ```bash
   ./gradlew assembleRelease
   # output: app/build/outputs/apk/release/app-release.apk
   ```

### Build an AAB for Play Store
```bash
./gradlew bundleRelease
# output: app/build/outputs/bundle/release/app-release.aab
```

---

## 3. Cleartext HTTP note

The bundled `network_security_config.xml` allows cleartext **only** to
`localhost`/`10.0.2.2`/`127.0.0.1` for local development. Production deployments
must serve the backend over HTTPS (e.g. behind nginx/Caddy or a managed load
balancer); no app change is needed once the URL is `https://`.
