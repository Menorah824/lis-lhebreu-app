// Réglages de l'appli Android, appliqués après « npx cap add android »
const fs = require('fs'), p = require('path');
const M = 'android/app/src/main', R = `${M}/res`;
const rd = f => fs.readFileSync(f, 'utf8'), wr = (f, s) => fs.writeFileSync(f, s);

// icônes (normale, ronde, adaptative) — fond orange de l'icône
for (const d of ['mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi'])
  for (const n of ['ic_launcher', 'ic_launcher_round', 'ic_launcher_foreground'])
    fs.copyFileSync(`res/android/mipmap-${d}__${n}.png`, `${R}/mipmap-${d}/${n}.png`);
wr(`${R}/values/ic_launcher_background.xml`,
  '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="ic_launcher_background">#FDB42D</color>\n</resources>\n');
// l'icône vectorielle par défaut ne doit pas passer devant la nôtre
try { fs.unlinkSync(`${R}/drawable-v24/ic_launcher_foreground.xml`); } catch (e) {}

// écran de démarrage
for (const d of fs.readdirSync(R).filter(d => d.startsWith('drawable')))
  if (fs.existsSync(`res/android/${d}__splash.png`)) fs.copyFileSync(`res/android/${d}__splash.png`, `${R}/${d}/splash.png`);

// vertical seulement
const mf = `${M}/AndroidManifest.xml`;
let s = rd(mf);
if (!s.includes('screenOrientation'))
  s = s.replace('android:name=".MainActivity"', 'android:name=".MainActivity"\n            android:screenOrientation="portrait"');
wr(mf, s);

// numéro de version et signature (clé d'envoi lue dans les variables secrètes de Codemagic)
const bg = 'android/app/build.gradle';
s = rd(bg);
const code = parseInt(process.env.BUILD_NUMBER || '1', 10) + 100;
s = s.replace(/versionCode \d+/, `versionCode ${code}`);
if (!s.includes('signingConfigs')) {
  s = s.replace('    buildTypes {', `    signingConfigs {
        release {
            storeFile file(System.getenv("KS_PATH") ?: "upload.jks")
            storePassword System.getenv("KS_PASS")
            keyAlias "upload"
            keyPassword System.getenv("KS_PASS")
        }
    }
    buildTypes {`);
  s = s.replace(/(release \{\n\s*minifyEnabled) true/, '$1 false');
  s = s.replace(/(buildTypes \{\n\s*release \{\n)/, '$1            signingConfig signingConfigs.release\n');
}
wr(bg, s);
console.log('Réglages Android appliqués, versionCode', code);
