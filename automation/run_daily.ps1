<#
.SYNOPSIS
    ConversAudit Daily Automation Script for Windows Task Scheduler.
    Runs the full audit pipeline and logs output to a timestamped log file.

.DESCRIPTION
    This script is designed to be called by Windows Task Scheduler on a daily schedule.
    It activates the Python virtual environment (if present), runs the conversaudit CLI,
    and saves logs to the logs/ directory.

.PARAMETER InputDir
    Path to the directory containing transcript files. Default: data\transcripts

.PARAMETER OutputDir
    Path to the output reports directory. Default: reports

.PARAMETER RubricPath
    Path to the rubric JSON file. Default: rubrics\default_rubric.json

.PARAMETER SheetsName
    Optional: Google Sheets spreadsheet name to push results to.

.PARAMETER CredentialsPath
    Optional: Path to Google service account credentials JSON.
#>

param(
    [string]$InputDir      = "data\transcripts",
    [string]$OutputDir     = "reports",
    [string]$RubricPath    = "rubrics\default_rubric.json",
    [string]$SheetsName    = "",
    [string]$CredentialsPath = "credentials.json"
)

# ── Configuration ──────────────────────────────────────────────────────────────

# Set the project root to the directory where this script lives
$ProjectRoot  = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
$LogDir       = Join-Path $ProjectRoot "logs"
$Timestamp    = Get-Date -Format "yyyyMMdd_HHmmss"
$LogFile      = Join-Path $LogDir "conversaudit_$Timestamp.log"
$VenvPython   = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$SystemPython = "python"

# ── Helpers ────────────────────────────────────────────────────────────────────

function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $entry = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] [$Level] $Message"
    Write-Host $entry
    Add-Content -Path $LogFile -Value $entry
}

# ── Setup ──────────────────────────────────────────────────────────────────────

# Create log directory if it doesn't exist
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir | Out-Null
}

# Create output directory if it doesn't exist
$AbsOutputDir = Join-Path $ProjectRoot $OutputDir
if (-not (Test-Path $AbsOutputDir)) {
    New-Item -ItemType Directory -Path $AbsOutputDir | Out-Null
}

Write-Log "==== ConversAudit Daily Run Started ===="
Write-Log "Project root: $ProjectRoot"
Write-Log "Input:        $InputDir"
Write-Log "Output:       $OutputDir"
Write-Log "Rubric:       $RubricPath"

# ── Resolve Python Interpreter ─────────────────────────────────────────────────

if (Test-Path $VenvPython) {
    $PythonExe = $VenvPython
    Write-Log "Using virtual environment Python: $PythonExe"
} else {
    $PythonExe = $SystemPython
    Write-Log "Virtual environment not found. Using system Python: $PythonExe" "WARN"
}

# ── Build Command Arguments ────────────────────────────────────────────────────

$AbsInputDir   = Join-Path $ProjectRoot $InputDir
$AbsRubricPath = Join-Path $ProjectRoot $RubricPath
$MainScript    = Join-Path $ProjectRoot "conversaudit.py"

$Args = @(
    $MainScript,
    "--input",  $AbsInputDir,
    "--output", $AbsOutputDir,
    "--rubric", $AbsRubricPath,
    "--log-file", $LogFile
)

if ($SheetsName -ne "") {
    $AbsCreds = Join-Path $ProjectRoot $CredentialsPath
    $Args += @("--sheets", $SheetsName, "--credentials", $AbsCreds)
    Write-Log "Google Sheets integration: '$SheetsName'"
}

# ── Execute ────────────────────────────────────────────────────────────────────

Write-Log "Executing: $PythonExe $Args"

try {
    $Process = Start-Process -FilePath $PythonExe `
        -ArgumentList $Args `
        -WorkingDirectory $ProjectRoot `
        -Wait `
        -PassThru `
        -NoNewWindow

    if ($Process.ExitCode -eq 0) {
        Write-Log "==== ConversAudit run completed successfully. ExitCode=0 ====" "INFO"
    } else {
        Write-Log "==== ConversAudit run FAILED. ExitCode=$($Process.ExitCode) ====" "ERROR"
        exit $Process.ExitCode
    }
} catch {
    Write-Log "Exception during ConversAudit execution: $_" "ERROR"
    exit 1
}

Write-Log "Log saved to: $LogFile"
