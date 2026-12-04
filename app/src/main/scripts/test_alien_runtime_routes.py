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

# Regression: first-run catalog must list bundled drivers and use a local snapshot before network.
onboarding=(root/"OnboardingActivity.java").read_text()
assert "enumerateBundledDriverIds()" in onboarding
assert "installBundledDriver(" in onboarding
assert "RemoteDriverCatalog.loadCached(this)" in onboarding
assert onboarding.index("rebuildCatalog();") < onboarding.index("loadCatalog();")
assert "extractAssetWithProgress(" in manager
assert "value * 95 / 100" in manager
assert "network.execute(" in onboarding
assert (Path(__file__).resolve().parents[1]/"assets/alien/driver-catalog-snapshot.json").is_file()
print("PASS: bundled-driver discovery and asset extraction progress routes")
