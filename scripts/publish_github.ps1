param(
    [Parameter(Mandatory=$true)][string]$RepoUrl,
    [string]$Branch = "main",
    [string]$Message = "УП.01: реализация программных модулей"
)

# Публикация исходников приложения в удалённом репозитории GitHub.
Set-Location -Path (Split-Path -Parent $PSScriptRoot)

if (-not (Test-Path .git)) {
    git init -b $Branch
}

git remote get-url origin 2>$null
if ($LASTEXITCODE -ne 0) {
    git remote add origin $RepoUrl
} else {
    git remote set-url origin $RepoUrl
}

git add server client web reports importer tests scripts README.md requirements.txt .env.example .gitignore
git commit -m $Message
git push -u origin $Branch

Write-Host "Проект опубликован: $RepoUrl"
