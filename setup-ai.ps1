# Configure optional AI chat and SMS/WhatsApp keys locally.
# Secrets are written only to .env (gitignored) — never to GitHub.

$envPath = Join-Path (Get-Location) ".env"
$lines = @()
if (Test-Path $envPath) {
    $lines = Get-Content $envPath
}

$managed = @(
    "AI_PROVIDER",
    "AI_API_KEY",
    "AI_MODEL",
    "TWILIO_ACCOUNT_SID",
    "TWILIO_AUTH_TOKEN",
    "TWILIO_FROM_NUMBER",
    "TWILIO_WHATSAPP_NUMBER"
)
$lines = $lines | Where-Object {
    $line = $_.Trim()
    -not ($managed | Where-Object { $line -match "^$_=" })
}

function Read-Secret([string]$prompt) {
    try {
        $secure = Read-Host $prompt -AsSecureString
        return [System.Runtime.InteropServices.Marshal]::PtrToStringAuto(
            [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
        )
    } catch {
        $value = Read-Host $prompt -MaskInput
        return $value
    }
}

Write-Host "Gemini free key: https://aistudio.google.com/app/apikey"
$gemini = Read-Secret "AI_API_KEY (Enter to skip)"
if ($gemini) {
    $lines += "AI_PROVIDER=gemini"
    $lines += "AI_API_KEY=$gemini"
    $lines += "AI_MODEL=gemini-2.0-flash"
}

Write-Host ""
Write-Host "Twilio free trial: https://www.twilio.com/try-twilio"
$sid = Read-Host "TWILIO_ACCOUNT_SID (Enter to skip)"
if ($sid) {
    $token = Read-Secret "TWILIO_AUTH_TOKEN"
    $from = Read-Host "TWILIO_FROM_NUMBER (E.164, e.g. +15551234567)"
    $lines += "TWILIO_ACCOUNT_SID=$sid"
    $lines += "TWILIO_AUTH_TOKEN=$token"
    $lines += "TWILIO_FROM_NUMBER=$from"
    $wa = Read-Host "TWILIO_WHATSAPP_NUMBER (Enter to skip)"
    if ($wa) { $lines += "TWILIO_WHATSAPP_NUMBER=$wa" }
}

$lines = $lines | Where-Object { $_.Trim() -ne "" }
$lines += ""
Set-Content -Path $envPath -Value $lines -Encoding UTF8
Write-Host ""
Write-Host "Saved to .env (gitignored). Restart the Flask server to apply."
Write-Host "For Vercel, add the same keys in Project > Settings > Environment Variables and redeploy."
