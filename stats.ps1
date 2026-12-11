$root = "D:\AQVERA"
$excludes = @('node_modules','.git','__pycache__','.venv','venv','.next','dist','out','playwright-report','test-results','.pytest_cache','.tooling','htmlcov','.agents','.mypy_cache','.ruff_cache')

function Test-Excluded($p) {
    foreach ($ex in $excludes) {
        if ($p -like "*\$ex\*" -or $p -like "*\$ex") { return $true }
    }
    return $false
}

Write-Host "Scanning $root ..." -ForegroundColor Yellow

$files   = @(Get-ChildItem $root -Recurse -File      -Force -ErrorAction SilentlyContinue | Where-Object { -not (Test-Excluded $_.FullName) })
$folders = @(Get-ChildItem $root -Recurse -Directory -Force -ErrorAction SilentlyContinue | Where-Object { -not (Test-Excluded $_.FullName) })

$extMap = @{
    '.py'='Python'; '.ts'='TypeScript'; '.tsx'='TypeScript (TSX)';
    '.js'='JavaScript'; '.jsx'='JavaScript (JSX)'; '.mjs'='JavaScript (ESM)';
    '.json'='JSON'; '.md'='Markdown'; '.css'='CSS'; '.html'='HTML';
    '.sql'='SQL'; '.yml'='YAML'; '.yaml'='YAML'; '.toml'='TOML';
    '.ini'='INI'; '.env'='ENV'; '.txt'='Text'; '.sh'='Shell'; '.ps1'='PowerShell';
    '.cfg'='Config'; '.xml'='XML'; '.svg'='SVG'
}
$codeExts = @('.py','.ts','.tsx','.js','.jsx','.mjs','.css','.html','.sql','.sh','.ps1')

$langFiles = @{}; $langLines = @{}; $totalLines = 0
foreach ($f in $files) {
    $ext = $f.Extension.ToLower()
    $lang = if ($extMap.ContainsKey($ext)) { $extMap[$ext] } else { 'Other' }
    if (-not $langFiles.ContainsKey($lang)) { $langFiles[$lang] = 0 }
    $langFiles[$lang]++
    if ($codeExts -contains $ext) {
        $lc = (Get-Content $f.FullName -ErrorAction SilentlyContinue | Measure-Object -Line).Lines
        if (-not $lc) { $lc = 0 }
        if (-not $langLines.ContainsKey($lang)) { $langLines[$lang] = 0 }
        $langLines[$lang] += $lc
        $totalLines += $lc
    }
}

$apiRoutes = @()
$pyFiles = $files | Where-Object { $_.Extension -eq '.py' }
foreach ($f in $pyFiles) {
    $content = Get-Content $f.FullName -Raw -ErrorAction SilentlyContinue
    if ($content) {
        $matches = [regex]::Matches($content, '@(router|app)\.(get|post|put|delete|patch|api_route)\(\s*"([^"]*)"')
        foreach ($m in $matches) {
            $apiRoutes += ("{0,-7} {1,-45} -> {2}" -f $m.Groups[2].Value.ToUpper(), $m.Groups[3].Value, $f.Name)
        }
    }
}

Write-Host ""
Write-Host "=======================================================" -ForegroundColor Cyan
Write-Host "  AQVERA PROJECT STATISTICS" -ForegroundColor Yellow
Write-Host "=======================================================" -ForegroundColor Cyan
Write-Host ("  Total files:              {0}" -f $files.Count) -ForegroundColor Green
Write-Host ("  Total folders:            {0}" -f $folders.Count) -ForegroundColor Green
Write-Host ("  Total lines of code:      {0}" -f $totalLines) -ForegroundColor Green
Write-Host ("  Total API endpoints:      {0}" -f $apiRoutes.Count) -ForegroundColor Green

Write-Host ""
Write-Host "-------------------------------------------------------" -ForegroundColor Cyan
Write-Host "  FILES BY LANGUAGE" -ForegroundColor Yellow
Write-Host "-------------------------------------------------------" -ForegroundColor Cyan
$langFiles.GetEnumerator() | Sort-Object Value -Descending | ForEach-Object {
    Write-Host ("  {0,-25} {1,6} files" -f $_.Key, $_.Value)
}

Write-Host ""
Write-Host "-------------------------------------------------------" -ForegroundColor Cyan
Write-Host "  LINES OF CODE BY LANGUAGE" -ForegroundColor Yellow
Write-Host "-------------------------------------------------------" -ForegroundColor Cyan
$langLines.GetEnumerator() | Sort-Object Value -Descending | ForEach-Object {
    Write-Host ("  {0,-25} {1,8} lines" -f $_.Key, $_.Value)
}

Write-Host ""
Write-Host "-------------------------------------------------------" -ForegroundColor Cyan
Write-Host "  FRAMEWORKS & LIBRARIES DETECTED" -ForegroundColor Yellow
Write-Host "-------------------------------------------------------" -ForegroundColor Cyan
$fw = @()
if (Test-Path "$root\backend\requirements.txt") {
    $req = Get-Content "$root\backend\requirements.txt" -Raw
    foreach ($pair in @(
        @('fastapi','FastAPI'), @('uvicorn','Uvicorn'), @('sqlalchemy','SQLAlchemy'),
        @('alembic','Alembic'), @('pydantic','Pydantic'), @('python-jose','python-jose (JWT)'),
        @('passlib','passlib'), @('bcrypt','bcrypt'), @('python-multipart','python-multipart'),
        @('pypdf','pypdf'), @('python-docx','python-docx'), @('python-pptx','python-pptx')
    )) { if ($req -match $pair[0]) { $fw += $pair[1] } }
}
if (Test-Path "$root\frontend\package.json") {
    $pkg = Get-Content "$root\frontend\package.json" -Raw
    foreach ($pair in @(
        @('"next"','Next.js'), @('"react"','React'), @('"react-dom"','React DOM'),
        @('tailwind','Tailwind CSS'), @('playwright','Playwright'),
        @('typescript','TypeScript'), @('eslint','ESLint'), @('axe-core','axe-core (a11y)')
    )) { if ($pkg -match $pair[0]) { $fw += $pair[1] } }
}
$fw | Sort-Object -Unique | ForEach-Object { Write-Host "  - $_" -ForegroundColor White }

Write-Host ""
Write-Host "-------------------------------------------------------" -ForegroundColor Cyan
Write-Host "  ALL API ENDPOINTS" -ForegroundColor Yellow
Write-Host "-------------------------------------------------------" -ForegroundColor Cyan
$apiRoutes | Sort-Object | ForEach-Object { Write-Host "  $_" -ForegroundColor Gray }

Write-Host ""
Write-Host "=======================================================" -ForegroundColor Cyan
