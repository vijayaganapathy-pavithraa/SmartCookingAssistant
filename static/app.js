// Smart Cooking Assistant - Frontend Client Logic

// Application State
let activeRecipe = {
    title: "No Recipe Loaded",
    ingredients: [],
    steps: []
};
let currentStepIndex = -1;
let detectedIngredients = new Set();
let cameraStream = null;
let ttsEnabled = true;
let currentScale = 1.0;

// Timer State
let timerInterval = null;
let timerSecondsRemaining = 0;
let timerTotalSeconds = 0;

// DOM Elements
const apiStatusIndicator = document.getElementById('api-status-indicator');
const apiStatusText = document.getElementById('api-status-text');
const samplesContainer = document.getElementById('samples-container');
const recipeFileInput = document.getElementById('recipe-file-input');
const activeRecipeTitle = document.getElementById('active-recipe-title');
const recipeIngredientsList = document.getElementById('recipe-ingredients-list');

// Camera & Detection
const cameraStreamVideo = document.getElementById('camera-stream');
const cameraPlaceholder = document.getElementById('camera-placeholder');
const cameraScanLine = document.getElementById('camera-scan-line');
const btnStartCamera = document.getElementById('btn-start-camera');
const btnStopCamera = document.getElementById('btn-stop-camera');
const btnCapture = document.getElementById('btn-capture');
const btnUploadTrigger = document.getElementById('btn-upload-trigger');
const ingredientImageInput = document.getElementById('ingredient-image-input');
const simulatedIngredientSelect = document.getElementById('simulated-ingredient-select');

// Detection Box
const detectionResultBox = document.getElementById('detection-result-box');
const detectCategory = document.getElementById('detect-category');
const detectName = document.getElementById('detect-name');
const detectConfidence = document.getElementById('detect-confidence');
const detectDescription = document.getElementById('detect-description');
const detectUsage = document.getElementById('detect-usage');
const recipeMatchBlock = document.getElementById('recipe-match-block');
const matchStatusLabel = document.getElementById('match-status-label');
const matchAmountLabel = document.getElementById('match-amount-label');
const matchAddInstructions = document.getElementById('match-add-instructions');

// Guide Wizard
const guideStepNumber = document.getElementById('guide-step-number');
const guideStepText = document.getElementById('guide-step-text');
const guideHintsBox = document.getElementById('guide-hints-box');
const guideHintsText = document.getElementById('guide-hints-text');
const btnPrevStep = document.getElementById('btn-prev-step');
const btnNextStep = document.getElementById('btn-next-step');
const btnTtsToggle = document.getElementById('btn-tts-toggle');
const guideProgressBar = document.getElementById('guide-progress-bar');

// Timer
const stepTimerContainer = document.getElementById('step-timer-container');
const timerDisplay = document.getElementById('timer-display');
const btnTimerStart = document.getElementById('btn-timer-start');
const btnTimerPause = document.getElementById('btn-timer-pause');
const btnTimerReset = document.getElementById('btn-timer-reset');

const hiddenCanvas = document.getElementById('hidden-canvas');

// ----------------------------------------------------
// Initialization
// ----------------------------------------------------
window.addEventListener('DOMContentLoaded', () => {
    checkApiStatus();
    loadSampleRecipes();
    setupEventListeners();
    speak("Welcome to Smart Cooking Assistant. Please load a recipe to begin.");
});

// ----------------------------------------------------
// Setup Event Listeners
// ----------------------------------------------------
function setupEventListeners() {
    // Recipe Uploads
    recipeFileInput.addEventListener('change', handleRecipeFileUpload);
    
    // Servings Scale Controls
    const btnScale05 = document.getElementById('btn-scale-05');
    const btnScale1x = document.getElementById('btn-scale-1x');
    const btnScale2x = document.getElementById('btn-scale-2x');
    if (btnScale05) btnScale05.addEventListener('click', () => updateScale(0.5, btnScale05));
    if (btnScale1x) btnScale1x.addEventListener('click', () => updateScale(1.0, btnScale1x));
    if (btnScale2x) btnScale2x.addEventListener('click', () => updateScale(2.0, btnScale2x));

    // Camera Handlers
    btnStartCamera.addEventListener('click', startCamera);
    btnStopCamera.addEventListener('click', stopCamera);
    btnCapture.addEventListener('click', captureAndScan);
    
    // Ingredient Upload & Simulation
    btnUploadTrigger.addEventListener('click', () => ingredientImageInput.click());
    ingredientImageInput.addEventListener('change', handleIngredientImageUpload);
    simulatedIngredientSelect.addEventListener('change', handleSimulatedSelect);
    
    // Cooking Step Navigation
    btnPrevStep.addEventListener('click', prevStep);
    btnNextStep.addEventListener('click', nextStep);
    btnTtsToggle.addEventListener('click', toggleTts);
    
    // Timer Handlers
    btnTimerStart.addEventListener('click', startTimer);
    btnTimerPause.addEventListener('click', pauseTimer);
    btnTimerReset.addEventListener('click', resetTimer);
}

// ----------------------------------------------------
// Backend API Integration
// ----------------------------------------------------

async function checkApiStatus() {
    try {
        const res = await fetch('/api/config');
        const data = await res.json();
        
        apiStatusIndicator.className = 'status-indicator';
        if (data.has_gemini) {
            apiStatusIndicator.classList.add('active');
            apiStatusText.textContent = "Gemini API Connected";
        } else {
            apiStatusIndicator.classList.add('simulation');
            apiStatusText.textContent = "Simulation Mode Active";
        }
    } catch (e) {
        console.error("Failed to fetch API config:", e);
        apiStatusIndicator.className = 'status-indicator';
        apiStatusText.textContent = "Server Offline";
    }
}

async function loadSampleRecipes() {
    try {
        const res = await fetch('/api/samples');
        const samples = await res.json();
        
        samplesContainer.innerHTML = '';
        samples.forEach((sample, idx) => {
            const btn = document.createElement('button');
            btn.className = 'btn-sample';
            btn.textContent = sample.title;
            btn.title = sample.title;
            btn.addEventListener('click', () => loadRecipeData(sample));
            samplesContainer.appendChild(btn);
        });
    } catch (e) {
        console.error("Failed to load sample recipes:", e);
        samplesContainer.innerHTML = '<p style="color:var(--color-danger); font-size:0.75rem;">Error loading samples</p>';
    }
}

async function handleRecipeFileUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);
    
    activeRecipeTitle.textContent = "Parsing Recipe...";
    recipeIngredientsList.innerHTML = `
        <li style="color:var(--text-muted); text-align:center; padding:1.5rem 0;">
            <div class="loading-spinner" style="margin-bottom:0.5rem;"></div>
            <div>Extracting text and identifying ingredients...</div>
        </li>
    `;

    try {
        const res = await fetch('/api/upload-recipe', {
            method: 'POST',
            body: formData
        });
        
        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.error || "Failed to parse recipe file.");
        }
        
        const data = await res.json();
        loadRecipeData(data.recipe);
        speak(`Successfully loaded recipe: ${data.recipe.title}`);
    } catch (e) {
        console.error(e);
        activeRecipeTitle.textContent = "Load Failed";
        recipeIngredientsList.innerHTML = `
            <li style="color:var(--color-danger); text-align:center; padding:1.5rem 0; font-size:0.85rem;">
                ❌ Error: ${e.message}
            </li>
        `;
    }
}

// ----------------------------------------------------
// Recipe State Management
// ----------------------------------------------------
function loadRecipeData(recipe) {
    activeRecipe = recipe;
    detectedIngredients.clear();
    currentStepIndex = 0;
    
    // Reset scale state to 1x on new recipe
    currentScale = 1.0;
    ['btn-scale-05', 'btn-scale-2x'].forEach(id => {
        const btn = document.getElementById(id);
        if (btn) {
            btn.classList.remove('active');
            btn.style.background = 'rgba(255, 255, 255, 0.05)';
            btn.style.borderColor = 'var(--border-color)';
            btn.style.color = 'var(--text-main)';
        }
    });
    const btn1x = document.getElementById('btn-scale-1x');
    if (btn1x) {
        btn1x.classList.add('active');
        btn1x.style.background = 'var(--color-primary)';
        btn1x.style.borderColor = 'var(--color-primary)';
        btn1x.style.color = '#fff';
    }

    // Update active recipe backend state
    fetch('/api/active-recipe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(activeRecipe)
    });

    renderRecipeUI();
    renderStepGuide();
}

function updateScale(scale, btnElement) {
    currentScale = scale;
    ['btn-scale-05', 'btn-scale-1x', 'btn-scale-2x'].forEach(id => {
        const btn = document.getElementById(id);
        if (btn) {
            btn.classList.remove('active');
            btn.style.background = 'rgba(255, 255, 255, 0.05)';
            btn.style.borderColor = 'var(--border-color)';
            btn.style.color = 'var(--text-main)';
        }
    });
    btnElement.classList.add('active');
    btnElement.style.background = 'var(--color-primary)';
    btnElement.style.borderColor = 'var(--color-primary)';
    btnElement.style.color = '#fff';

    renderRecipeUI();
    updateStepHintsForActiveStep();
}

function renderRecipeUI() {
    activeRecipeTitle.textContent = activeRecipe.title;
    recipeIngredientsList.innerHTML = '';
    
    if (!activeRecipe.ingredients || activeRecipe.ingredients.length === 0) {
        recipeIngredientsList.innerHTML = '<li style="color:var(--text-muted); font-size:0.85rem;">No ingredients listed.</li>';
        return;
    }
    
    activeRecipe.ingredients.forEach((ing) => {
        const isDetected = isIngredientDetected(ing.name);
        
        const li = document.createElement('li');
        li.className = `ingredient-item ${isDetected ? 'detected' : ''}`;
        li.id = `ing-item-${cleanId(ing.name)}`;
        
        const check = document.createElement('div');
        check.className = 'ingredient-check';
        check.innerHTML = '✓';
        
        const nameSpan = document.createElement('span');
        nameSpan.className = 'ingredient-name';
        nameSpan.textContent = ing.name;
        
        let displayQty = ing.quantity;
        const numVal = parseFloat(ing.quantity);
        if (!isNaN(numVal)) {
            displayQty = Number((numVal * currentScale).toFixed(2)).toString();
        }
        
        const qtySpan = document.createElement('span');
        qtySpan.className = 'ingredient-qty';
        qtySpan.textContent = `${displayQty} ${ing.unit}`.stripTrailingEmpty();
        
        li.appendChild(check);
        li.appendChild(nameSpan);
        li.appendChild(qtySpan);
        recipeIngredientsList.appendChild(li);
    });
}

function isIngredientDetected(ingName) {
    const nameLower = ingName.toLowerCase();
    for (let det of detectedIngredients) {
        const detLower = det.toLowerCase();
        if (nameLower.includes(detLower) || detLower.includes(nameLower)) {
            return true;
        }
    }
    return false;
}

// ----------------------------------------------------
// Camera System
// ----------------------------------------------------
async function startCamera() {
    cameraPlaceholder.style.display = 'none';
    cameraStreamVideo.style.display = 'block';
    cameraScanLine.style.display = 'block';
    
    try {
        cameraStream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: 'environment' }
        });
        cameraStreamVideo.srcObject = cameraStream;
        btnStartCamera.style.display = 'none';
        btnStopCamera.style.display = 'block';
        btnCapture.disabled = false;
    } catch (e) {
        console.error("Camera access error:", e);
        cameraPlaceholder.style.display = 'flex';
        cameraStreamVideo.style.display = 'none';
        cameraScanLine.style.display = 'none';
        alert("Could not access camera. Please check permissions or use the file upload / simulation selector.");
    }
}

function stopCamera() {
    if (cameraStream) {
        cameraStream.getTracks().forEach(track => track.stop());
        cameraStream = null;
    }
    cameraStreamVideo.srcObject = null;
    cameraStreamVideo.style.display = 'none';
    cameraScanLine.style.display = 'none';
    cameraPlaceholder.style.display = 'flex';
    
    btnStartCamera.style.display = 'block';
    btnStopCamera.style.display = 'none';
    btnCapture.disabled = true;
}

async function captureAndScan() {
    if (!cameraStream) return;
    
    // Draw frame to canvas
    const ctx = hiddenCanvas.getContext('2d');
    ctx.drawImage(cameraStreamVideo, 0, 0, hiddenCanvas.width, hiddenCanvas.height);
    const dataUrl = hiddenCanvas.toDataURL('image/jpeg');
    
    processIngredientScan(dataUrl, "camera_capture.jpg", "");
}

async function handleIngredientImageUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const reader = new FileReader();
    reader.onload = function(e) {
        const dataUrl = e.target.result;
        processIngredientScan(dataUrl, file.name, "");
    };
    reader.readAsDataURL(file);
}

function handleSimulatedSelect() {
    const selectedValue = simulatedIngredientSelect.value;
    if (!selectedValue) return;
    
    processIngredientScan("", "", selectedValue);
    // Reset selection after trigger
    simulatedIngredientSelect.value = "";
}

async function processIngredientScan(imageB64, filename, simulatedHint) {
    detectionResultBox.style.display = 'block';
    detectionResultBox.innerHTML = `
        <div style="text-align: center; padding: 1.5rem 0;">
            <div class="loading-spinner" style="margin-bottom: 0.5rem;"></div>
            <div style="font-size:0.85rem; color:var(--text-muted);">AI is identifying the ingredient...</div>
        </div>
    `;
    
    try {
        const res = await fetch('/api/detect-ingredient', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                image: imageB64,
                filename: filename,
                simulated_hint: simulatedHint
            })
        });
        
        if (!res.ok) throw new Error("Ingredient scanning request failed.");
        
        const result = await res.json();
        
        if (result.rejected) {
            detectionResultBox.innerHTML = `
                <div style="background: rgba(239, 71, 111, 0.08); border: 1px solid rgba(239, 71, 111, 0.2); border-radius: 12px; padding: 1rem; text-align: center;">
                    <div style="color: var(--color-danger); font-size: 1rem; font-weight: 700; margin-bottom: 0.5rem; display: flex; align-items: center; justify-content: center; gap: 0.4rem;">
                        ❌ Detection Rejected
                    </div>
                    <p style="font-size: 0.8rem; color: var(--text-main); line-height: 1.4; margin-bottom: 0.25rem;">
                        ${result.error}
                    </p>
                </div>
            `;
            speak("Ingredient scan rejected. Please adjust lighting and scan again.");
            return;
        }
        
        renderIngredientResult(result);
    } catch (e) {
        console.error(e);
        detectionResultBox.innerHTML = `
            <div style="color:var(--color-danger); text-align:center; padding:1rem; font-size:0.85rem;">
                ❌ Scanner Error: ${e.message}
            </div>
        `;
    }
}

function renderIngredientResult(result) {
    const confidencePercentage = Math.round(result.confidence * 100);
    
    // Safety check: check if confirmation is required and not yet confirmed
    const needsConfirm = result.requires_confirmation;

    if (!needsConfirm) {
        // Automatically accept high confidence detections
        detectedIngredients.add(result.name);
        renderRecipeUI();
        updateStepHints(result);
    }

    const matchHtml = result.needed_for_recipe 
        ? `<div class="recipe-match-block">
                <div class="match-status yes">✓ Needed for Recipe</div>
                <div class="match-amount">Recipe requires: ${result.recipe_quantity}</div>
                <div class="match-add-instructions">${result.how_to_add}</div>
           </div>`
        : `<div class="recipe-match-block" style="background: rgba(239, 71, 111, 0.05); border-color: rgba(239, 71, 111, 0.15)">
                <div class="match-status no">⚠ Not in active recipe</div>
                <div class="match-add-instructions">${result.how_to_add}</div>
           </div>`;

    let usagePoints = '';
    result.usage.forEach(point => {
        usagePoints += `<li>${point}</li>`;
    });

    let confirmBoxHtml = '';
    if (needsConfirm) {
        confirmBoxHtml = `
            <div style="background: rgba(255, 182, 39, 0.08); border: 1px solid rgba(255, 182, 39, 0.2); border-radius: 12px; padding: 0.85rem; margin-bottom: 1rem; margin-top: 0.5rem;">
                <div style="color: var(--color-secondary); font-size: 0.85rem; font-weight: 700; margin-bottom: 0.35rem; display: flex; align-items: center; gap: 0.4rem;">
                    ⚠️ Safety Confirmation Required
                </div>
                <p style="font-size: 0.75rem; color: var(--text-main); line-height: 1.4; margin-bottom: 0.75rem;">
                    The scanner detected this ingredient with a low confidence score (${confidencePercentage}%). Please confirm if it is correct before proceeding.
                </p>
                <div style="display: flex; gap: 0.5rem;">
                    <button class="btn btn-secondary" id="btn-confirm-detection" style="flex:1; padding: 0.5rem; font-size: 0.75rem; background: var(--color-success); border-color: var(--color-success); color: var(--text-inverse); font-weight:700; box-shadow:none; cursor:pointer;">
                        ✓ Confirm Correct
                    </button>
                    <button class="btn btn-secondary" id="btn-reject-detection" style="flex:1; padding: 0.5rem; font-size: 0.75rem; background: var(--color-danger); border-color: var(--color-danger); color: #fff; font-weight:700; box-shadow:none; cursor:pointer;">
                        ❌ Reject Scan
                    </button>
                </div>
            </div>
        `;
    }

    const reasoningHtml = result.reasoning
        ? `<div style="margin-top: 0.75rem; padding: 0.75rem; background: rgba(255,255,255,0.02); border-radius: 10px; border-left: 3px solid var(--color-info);">
                <span style="font-size: 0.75rem; font-weight: 700; color: var(--color-info); text-transform: uppercase; letter-spacing: 0.5px; display: block; margin-bottom: 0.2rem;">Agent Reasoning:</span>
                <p style="font-size: 0.75rem; color: var(--text-muted); line-height: 1.4;">${result.reasoning}</p>
           </div>`
        : '';

    detectionResultBox.innerHTML = `
        <div class="result-header">
            <div class="result-name-block">
                <span class="result-category" id="detect-category">${result.category}</span>
                <h3 id="detect-name">${result.name}</h3>
            </div>
            <span class="confidence-score" id="detect-confidence" style="background:${needsConfirm ? 'rgba(239, 71, 111, 0.1)':'rgba(6, 214, 160, 0.1)'}; color:${needsConfirm ? 'var(--color-danger)':'var(--color-success)'}; border-color:${needsConfirm ? 'rgba(239, 71, 111, 0.2)':'rgba(6, 214, 160, 0.2)'};">${confidencePercentage}% match</span>
        </div>
        <p class="result-description" id="detect-description">${result.description}</p>
        
        ${confirmBoxHtml}
        
        <p style="font-size: 0.8rem; font-weight: 600; color: #fff; margin-bottom: 0.3rem;">Culinary Usage:</p>
        <ul class="usage-list" id="detect-usage">
            ${usagePoints}
        </ul>
        
        ${reasoningHtml}
        ${needsConfirm ? '' : matchHtml}
    `;

    // Hook button events for confirmation box if active
    if (needsConfirm) {
        document.getElementById('btn-confirm-detection').addEventListener('click', () => {
            // Confirm the detection
            detectedIngredients.add(result.name);
            renderRecipeUI();
            updateStepHints(result);
            
            // Re-render result without confirmation block
            result.requires_confirmation = false;
            renderIngredientResult(result);
        });

        document.getElementById('btn-reject-detection').addEventListener('click', () => {
            // Clear the result box
            detectionResultBox.style.display = 'none';
            detectionResultBox.innerHTML = '';
            speak("Scan rejected. Please reposition the ingredient and try scanning again.");
        });
    }

    // Read out result to user (represents voice assistant feedback)
    let ttsText = `Detected ${result.name}. `;
    if (needsConfirm) {
        ttsText += `Attention: Confidence is low. Please confirm this detection in the dashboard.`;
    } else if (result.needed_for_recipe) {
        ttsText += `This is needed in the recipe. Quantity required is ${result.recipe_quantity}. ${result.how_to_add}`;
    } else {
        ttsText += `This is not listed in the current recipe.`;
    }
    speak(ttsText);
}

// ----------------------------------------------------
// Guided Cooking Steps Wizard
// ----------------------------------------------------
function renderStepGuide() {
    if (!activeRecipe.steps || activeRecipe.steps.length === 0) {
        guideStepNumber.textContent = "Setup Required";
        guideStepText.textContent = "Please upload or select a recipe to begin guided cooking.";
        guideProgressBar.style.style = "width: 0%";
        btnPrevStep.disabled = true;
        btnNextStep.disabled = true;
        guideHintsBox.style.display = 'none';
        stepTimerContainer.style.display = 'none';
        return;
    }
    
    const stepCount = activeRecipe.steps.length;
    const progressPercent = ((currentStepIndex + 1) / stepCount) * 100;
    
    guideStepNumber.textContent = `Step ${currentStepIndex + 1} of ${stepCount}`;
    
    const stepTextContent = activeRecipe.steps[currentStepIndex];
    guideStepText.textContent = stepTextContent;
    guideProgressBar.style.width = `${progressPercent}%`;
    
    btnPrevStep.disabled = currentStepIndex === 0;
    btnNextStep.disabled = currentStepIndex === stepCount - 1;

    // Smart Timer detection from instructions text
    detectAndSetupTimer(stepTextContent);

    // Dynamic hints: check what ingredients are mentioned in this step
    updateStepHintsForActiveStep();

    // Voice synthesis readout
    speak(`Step ${currentStepIndex + 1}. ${stepTextContent}`);
}

function updateStepHintsForActiveStep() {
    if (!activeRecipe.ingredients) return;
    
    const stepTextLower = activeRecipe.steps[currentStepIndex].toLowerCase();
    const activeIngs = [];
    
    activeRecipe.ingredients.forEach(ing => {
        const ingNameLower = ing.name.toLowerCase();
        // Check if ingredient name matches words in the instruction
        if (stepTextLower.includes(ingNameLower) || ingNameLower.split(' ').some(word => word.length > 3 && stepTextLower.includes(word))) {
            activeIngs.push(ing);
        }
    });

    if (activeIngs.length > 0) {
        guideHintsBox.style.display = 'block';
        let hintsHtml = `<strong>Ingredients needed for this step:</strong><ul style="margin-top:0.35rem; padding-left:1rem;">`;
        activeIngs.forEach(ing => {
            const isScanned = isIngredientDetected(ing.name);
            const statusSymbol = isScanned ? "🟢 Scanned" : "🔴 Missing scan";
            let displayQty = ing.quantity;
            const numVal = parseFloat(ing.quantity);
            if (!isNaN(numVal)) {
                displayQty = Number((numVal * currentScale).toFixed(2)).toString();
            }
            hintsHtml += `<li style="font-size:0.75rem; color:var(--text-main); margin-bottom:0.25rem;">
                ${ing.name} (${displayQty} ${ing.unit}) - <span style="font-weight:600; color:${isScanned ? 'var(--color-success)':'var(--color-danger)'}">${statusSymbol}</span>
            </li>`;
        });
        hintsHtml += `</ul>`;
        guideHintsBox.innerHTML = `<h4>💡 Active Step Ingredients</h4>${hintsHtml}`;
    } else {
        guideHintsBox.style.display = 'none';
    }
}

// Call this when an ingredient has just been scanned to refresh checklist highlighting in active step
function updateStepHints(detectedResult) {
    updateStepHintsForActiveStep();
}

function nextStep() {
    if (currentStepIndex < activeRecipe.steps.length - 1) {
        currentStepIndex++;
        renderStepGuide();
    }
}

function prevStep() {
    if (currentStepIndex > 0) {
        currentStepIndex--;
        renderStepGuide();
    }
}

// ----------------------------------------------------
// Timer Engine
// ----------------------------------------------------
function detectAndSetupTimer(text) {
    // Clear existing timer
    stopTimerInterval();
    
    // Look for patterns like "10 minutes", "8-10 minutes", "5 mins", "30 seconds"
    const regexMinutes = /(\d+)\s*-\s*(\d+)\s*(minutes|minute|mins|min)/i;
    const regexSingleMin = /(\d+)\s*(minutes|minute|mins|min)/i;
    const regexSecs = /(\d+)\s*(seconds|second|secs|sec)/i;
    
    let seconds = 0;
    
    if (regexMinutes.test(text)) {
        const matches = text.match(regexMinutes);
        const avgMinutes = Math.round((parseInt(matches[1]) + parseInt(matches[2])) / 2);
        seconds = avgMinutes * 60;
    } else if (regexSingleMin.test(text)) {
        const matches = text.match(regexSingleMin);
        seconds = parseInt(matches[1]) * 60;
    } else if (regexSecs.test(text)) {
        const matches = text.match(regexSecs);
        seconds = parseInt(matches[1]);
    }
    
    if (seconds > 0) {
        stepTimerContainer.style.display = 'flex';
        timerSecondsRemaining = seconds;
        timerTotalSeconds = seconds;
        updateTimerDisplay();
        
        btnTimerStart.style.display = 'block';
        btnTimerPause.style.display = 'none';
    } else {
        stepTimerContainer.style.display = 'none';
    }
}

function updateTimerDisplay() {
    const mins = Math.floor(timerSecondsRemaining / 60);
    const secs = timerSecondsRemaining % 60;
    timerDisplay.textContent = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

function startTimer() {
    if (timerInterval) return;
    
    btnTimerStart.style.display = 'none';
    btnTimerPause.style.display = 'block';
    
    timerInterval = setInterval(() => {
        if (timerSecondsRemaining > 0) {
            timerSecondsRemaining--;
            updateTimerDisplay();
            
            // Audio ticking trigger warning in last 3 seconds
            if (timerSecondsRemaining === 0) {
                stopTimerInterval();
                speak("Timer completed! Proceed to the next step.");
                alert("Timer completed!");
            }
        }
    }, 1000);
}

function pauseTimer() {
    stopTimerInterval();
    btnTimerStart.style.display = 'block';
    btnTimerPause.style.display = 'none';
}

function resetTimer() {
    stopTimerInterval();
    timerSecondsRemaining = timerTotalSeconds;
    updateTimerDisplay();
    btnTimerStart.style.display = 'block';
    btnTimerPause.style.display = 'none';
}

function stopTimerInterval() {
    if (timerInterval) {
        clearInterval(timerInterval);
        timerInterval = null;
    }
}

// ----------------------------------------------------
// Voice Assistant (Speech Synthesis)
// ----------------------------------------------------
function toggleTts() {
    ttsEnabled = !ttsEnabled;
    if (ttsEnabled) {
        btnTtsToggle.innerHTML = '🔊';
        btnTtsToggle.classList.remove('active');
        speak("Voice guidance enabled.");
    } else {
        btnTtsToggle.innerHTML = '🔇';
        btnTtsToggle.classList.add('active');
        window.speechSynthesis.cancel();
    }
}

function speak(text) {
    if (!ttsEnabled) return;
    
    // Stop any current reading
    window.speechSynthesis.cancel();
    
    const utterance = new SpeechSynthesisUtterance(text);
    // Find a good voice if available
    const voices = window.speechSynthesis.getVoices();
    const preferredVoice = voices.find(voice => voice.lang.startsWith('en') && voice.name.includes('Google'));
    if (preferredVoice) {
        utterance.voice = preferredVoice;
    }
    
    utterance.rate = 1.05; // Slightly faster for natural feel
    window.speechSynthesis.speak(utterance);
}

// ----------------------------------------------------
// Helper Utilities
// ----------------------------------------------------
function cleanId(name) {
    return name.toLowerCase().replace(/[^a-z0-9]/g, '-');
}

// Extend string prototype for convenient sanitizing
String.prototype.stripTrailingEmpty = function() {
    return this.trim().replace(/\s+$/, '');
};
