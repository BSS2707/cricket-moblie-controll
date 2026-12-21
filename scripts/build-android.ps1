$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (!$env:CRICKET_KEYSTORE -or !$env:CRICKET_STORE_PASSWORD -or !$env:CRICKET_KEY_PASSWORD) {
    throw 'Set the three CRICKET signing environment variables before building a release.'
}
& '.\mobile_controller\android_app\gradlew.bat' -p mobile_controller\android_app assembleRelease
if ($LASTEXITCODE -ne 0) { throw 'Android release build failed.' }
Copy-Item 'mobile_controller\android_app\app\build\outputs\apk\release\app-release.apk' 'MobileController.apk' -Force
Write-Output 'Built MobileController.apk'
