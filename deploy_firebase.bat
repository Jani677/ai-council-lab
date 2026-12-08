@echo off
REM =====================================================
REM  COMMANDER AI PRO LAB — FIREBASE (Cloud Run) DEPLOY
REM  Ek dafa setup: Node.js + gcloud CLI install hona chahiye
REM  Ghalti aaye to har command dobara run karein
REM =====================================================

echo [1/6] Firebase login (browser khulega)...
call firebase login

echo [2/6] Google Cloud project set kar rahe hain...
set /p PROJECT_ID=Firebase project ID likhein (jaise commander-ai-lab):
call gcloud config set project %PROJECT_ID%

echo [3/6] Pehli dafa: APIs enable + Firebase project link...
call gcloud services enable run.googleapis.com cloudbuild.googleapis.com
call firebase use --add

echo [4/6] API key ko Cloud Run secret mein daal rahe hain...
set /p APIKEY=OpenRouter API key paste karein (sk-or-v1-...):
call gcloud secrets create openrouter-key --data-file=- <<< "%APIKEY%"

echo [5/6] App ko Cloud Run par build + deploy (pehli baar 5-10 min)...
call gcloud run deploy ai-council --source . --region asia-southeast1 --allow-unauthenticated --port 8080 --set-secrets=OPENROUTER_API_KEY=openrouter-key:latest

echo [6/6] Firebase Hosting URL ko Cloud Run se jod rahe hain...
call firebase deploy --only hosting

echo.
echo =====================================================
echo  DEPLOY DONE! Firebase console mein Hosting URL dekhein:
echo  https://%PROJECT_ID%.web.app
echo  (Region asia-southeast1 = Singapore, Pakistan ke liye fast)
echo =====================================================
pause
