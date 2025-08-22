@echo off
echo Installing packages for GitHub AI Mentor...
echo.

REM Upgrade pip, wheel, and setuptools first
echo Step 1: Upgrading pip, wheel, and setuptools...
python -m pip install --upgrade pip wheel setuptools
echo.

REM Install core packages that don't require compilation
echo Step 2: Installing core packages...
pip install -r requirements_simple.txt
echo.

REM Install numpy and pandas with pre-built wheels
echo Step 3: Installing numpy and pandas...
pip install numpy --only-binary :all:
pip install pandas --only-binary :all:
echo.

REM Install scikit-learn
echo Step 4: Installing scikit-learn...
pip install scikit-learn --only-binary :all:
echo.

REM Install PyTorch (CPU version to avoid CUDA issues)
echo Step 5: Installing PyTorch (CPU version)...
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
echo.

REM Install transformers and sentence-transformers
echo Step 6: Installing transformers...
pip install transformers sentence-transformers
echo.

REM Install faiss-cpu
echo Step 7: Installing faiss-cpu...
pip install faiss-cpu
echo.

echo.
echo Installation complete!
echo.
echo To run the application, use: streamlit run app_complete.py
pause
