# Captura as 6 telas em produção (navegação só pelos botões do cabeçalho). Uso: shots.sh <sufixo>
cd "/c/Users/MAICON~1.PAS/AppData/Local/Temp/claude/s/868013013027/scratchpad/exx"
D='C:\Users\MAICON~1.PAS\AppData\Local\Temp\claude\s\868013013027\scratchpad\exx'
i=0
for n in MainPage Malhas_PID Tendencias Acionamentos Energia Alarmes; do
  powershell -ExecutionPolicy Bypass -File navclick.ps1 $i >/dev/null
  powershell -ExecutionPolicy Bypass -Command "Start-Sleep -Seconds 4" 
  powershell -ExecutionPolicy Bypass -File cap.ps1 "$D\prod_${1}_${n}.png" | tail -1
  i=$((i+1))
done
powershell -ExecutionPolicy Bypass -File navclick.ps1 0 >/dev/null
