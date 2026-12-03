#!/usr/bin/env python3
"""Guard every UI path against network download of an APK-bundled runtime."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]/"java/com/winlator/cmod"
manager=(root/"core/ProtonPackageManager.java").read_text()
install=manager.split("boolean installRuntime(",1)[1].split("public static boolean downloadPackage",1)[0]
assert install.index("if (isBundledPackage(info)) return installBundledAlien") < install.index("downloadPackage(info,")
assert 'ALIEN_IDENTIFIER.equals(info.identifier)' in manager
for path in ["OnboardingActivity.java","ContainerDetailFragment.java","ui/settings/RuntimeSettingsSupport.kt"]:
    source=(root/path).read_text()
    assert "ProtonPackageManager.installRuntime(" in source, path
    assert "ProtonPackageManager.downloadPackage(" not in source, path
    assert "ProtonPackageManager.getPackages()" not in source, path
print("PASS: onboarding and both container editors share the offline-aware installer")
