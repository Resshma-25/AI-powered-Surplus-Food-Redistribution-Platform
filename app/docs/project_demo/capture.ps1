Set-Location $PSScriptRoot
Set-Location ../../backend
$py=".\.venv\Scripts\python.exe"
$server='C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqld.exe'
$data="$pwd\..\docs\project_demo\demo-test"
$init="$pwd\..\docs\project_demo\demo-init.sql"
$env:DB_PASSWORD=[guid]::NewGuid().ToString('N')
$env:DB_HOST='127.0.0.1'
$env:DB_PORT='33791'
$env:DB_USER='root'
$env:GEMINI_API_KEY=''
@("ALTER USER 'root'@'localhost' IDENTIFIED BY '$env:DB_PASSWORD';", (Get-Content ..\database\init.sql -Raw)) | Set-Content $init -Encoding ascii
& $server --no-defaults --initialize-insecure "--datadir=$data" --console
if ($LASTEXITCODE) {exit 1}
$proc=Start-Process -WindowStyle Hidden -FilePath $server -ArgumentList "--no-defaults --datadir=$data --bind-address=127.0.0.1 --port=33791 --mysqlx=OFF --init-file=$init" -PassThru
Start-Sleep -Seconds 7
$env:PYTHONDONTWRITEBYTECODE='1'
& $py ..\docs\project_demo\capture.py
$code=$LASTEXITCODE
& $py -c "from db import engine; engine.connect().exec_driver_sql('SHUTDOWN')"
if (!$LASTEXITCODE -and $proc.WaitForExit(20000) -and (Resolve-Path $data).Path -eq 'D:\APP\app\docs\project_demo\demo-test') {
Remove-Item -LiteralPath $init
Remove-Item -LiteralPath $data -Recurse -Force
}
exit $code
