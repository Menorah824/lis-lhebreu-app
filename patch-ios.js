// Réglages de l'appli iPhone, appliqués après « npx cap add ios »
const fs = require('fs'), p = require('path');
const A = 'ios/App/App';
const rd = f => fs.readFileSync(f, 'utf8'), wr = (f, s) => fs.writeFileSync(f, s);

// Info.plist : vertical seulement, nom affiché, pas de chiffrement, plein écran
let s = rd(`${A}/Info.plist`);
s = s.replace(/<key>UISupportedInterfaceOrientations<\/key>\s*<array>[\s\S]*?<\/array>/,
  '<key>UISupportedInterfaceOrientations</key>\n\t<array>\n\t\t<string>UIInterfaceOrientationPortrait</string>\n\t</array>');
s = s.replace(/\s*<key>UISupportedInterfaceOrientations~ipad<\/key>\s*<array>[\s\S]*?<\/array>/, '');
s = s.replace(/(<key>CFBundleDisplayName<\/key>\s*<string>)[^<]*(<\/string>)/, "$1Lis l'hébreu$2");
s = s.replace('<key>UIViewControllerBasedStatusBarAppearance</key>',
  '<key>ITSAppUsesNonExemptEncryption</key>\n\t<false/>\n\t<key>UIRequiresFullScreen</key>\n\t<true/>\n\t<key>UIViewControllerBasedStatusBarAppearance</key>');
wr(`${A}/Info.plist`, s);

// iPhone seulement
const px = 'ios/App/App.xcodeproj/project.pbxproj';
wr(px, rd(px).split('TARGETED_DEVICE_FAMILY = "1,2";').join('TARGETED_DEVICE_FAMILY = 1;'));

// le son s'entend même avec le bouton silencieux
const ad = `${A}/AppDelegate.swift`;
s = rd(ad);
if (!s.includes('AVFoundation')) {
  s = s.replace('import Capacitor\n', 'import Capacitor\nimport AVFoundation\n');
  s = s.replace(/(didFinishLaunchingWithOptions[^{]*\{\n)/,
    '$1        try? AVAudioSession.sharedInstance().setCategory(.playback, mode: .default, options: [.mixWithOthers])\n');
  wr(ad, s);
}

// icône et écran de démarrage
const X = `${A}/Assets.xcassets`;
fs.copyFileSync('res/icon-1024.png', `${X}/AppIcon.appiconset/AppIcon-512@2x.png`);
for (const f of ['splash-2732x2732.png', 'splash-2732x2732-1.png', 'splash-2732x2732-2.png'])
  fs.copyFileSync('res/splash.png', `${X}/Splash.imageset/${f}`);
console.log('Réglages iOS appliqués');
