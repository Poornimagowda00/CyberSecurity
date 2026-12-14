param(
    [ValidateSet("Manual", "Automatic")]
    [string]$Mode = "Manual",
    [string]$ApprovedBranch = "main",
    [int]$DelaySeconds = 10
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Invoke-Git {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments)
    & git @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Git command failed: git $($Arguments -join ' ')"
    }
}

function Get-ChangedFiles {
    $output = & git status --porcelain=v1
    if ($LASTEXITCODE -ne 0) {
        throw "Could not read Git status"
    }
    return $output
}

function Get-SecretFiles {
    $python = @'
import sys
sys.path.insert(0, "backend")
from app.git_service import git_service
status = git_service.status()
print("\n".join(git_service.check_secrets([item["path"] for item in status["changed_files"]])))
'@
    $result = $python | python -
    if ($LASTEXITCODE -ne 0) {
        throw "Secret scan failed"
    }
    return $result
}

if (-not (git remote get-url origin)) {
    throw "No origin remote is configured"
}

$branch = git branch --show-current
if ($branch -ne $ApprovedBranch) {
    throw "Current branch '$branch' does not match approved branch '$ApprovedBranch'"
}

do {
    $changes = Get-ChangedFiles
    if ($changes) {
        Write-Host "`nChanged files:"
        $changes | ForEach-Object { Write-Host $_ }

        $secrets = Get-SecretFiles
        if ($secrets) {
            throw "Secret or private files detected:`n$secrets"
        }

        if ($Mode -eq "Manual") {
            $approval = Read-Host "Type PUSH to stage, commit and push these changes"
            if ($approval -ne "PUSH") {
                Write-Host "Publish cancelled."
                break
            }
        }

        Invoke-Git add --all
        $staged = & git diff --cached --name-status
        if ($LASTEXITCODE -ne 0) {
            throw "Could not read staged changes"
        }
        if (-not $staged) {
            throw "No staged changes to commit"
        }

        $firstFile = ($staged | Select-Object -First 1) -replace '^[^\\t]+\\t', ''
        $message = "Project update: $firstFile"
        Invoke-Git commit -m $message

        $remoteBranch = & git ls-remote --heads origin $branch
        if ($LASTEXITCODE -ne 0) {
            throw "Could not query the remote branch"
        }
        if ($remoteBranch) {
            Invoke-Git pull --ff-only origin $branch
        }
        Invoke-Git push -u origin $branch

        $verified = & git ls-remote origin refs/heads/$branch
        if ($LASTEXITCODE -ne 0 -or -not $verified) {
            throw "GitHub push could not be verified"
        }
        Write-Host "Published commit: $($verified.Split()[0])"
        Write-Host "Repository: $(git remote get-url origin)"
    }

    if ($Mode -eq "Manual") {
        break
    }
    Start-Sleep -Seconds $DelaySeconds
} while ($true)
