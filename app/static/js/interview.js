document.addEventListener('DOMContentLoaded', () => {
    const video = document.getElementById('webcam');
    const questionText = document.getElementById('question-text');
    const qNum = document.getElementById('q-num');
    const transcriptDiv = document.getElementById('transcript');
    const startBtn = document.getElementById('start-btn');
    const stopBtn = document.getElementById('stop-btn');
    const nextBtn = document.getElementById('next-btn');
    const warningsDiv = document.getElementById('warnings');

    let currentQuestionIndex = 0;
    let recognition;
    let finalTranscript = '';

    // Initialize Webcam
    if (navigator.mediaDevices.getUserMedia) {
        navigator.mediaDevices.getUserMedia({ video: true })
            .then(stream => {
                video.srcObject = stream;
                startProctoring();
            })
            .catch(err => {
                console.error("Something went wrong with camera!", err);
                alert("Camera access is required for the interview.");
            });
    }

    // Initialize Speech Recognition
    if ('webkitSpeechRecognition' in window) {
        recognition = new webkitSpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;

        recognition.onresult = (event) => {
            let interimTranscript = '';
            for (let i = event.resultIndex; i < event.results.length; ++i) {
                if (event.results[i].isFinal) {
                    finalTranscript += event.results[i][0].transcript;
                } else {
                    interimTranscript += event.results[i][0].transcript;
                }
            }
            transcriptDiv.innerHTML = finalTranscript + '<i style="color: #888;">' + interimTranscript + '</i>';
        };

        recognition.onerror = (event) => {
            console.error("Speech recognition error", event.error);
        };
    } else {
        alert("Web Speech API is not supported in this browser. Please use Chrome.");
    }

    // Load first question
    loadQuestion(0);

    function loadQuestion(index) {
        if (index >= QUESTIONS.length) {
            // Finish Interview
            window.location.href = `/results/${SESSION_ID}`;
            return;
        }
        currentQuestionIndex = index;
        const q = QUESTIONS[index];
        qNum.textContent = index + 1;
        questionText.textContent = q.text;
        transcriptDiv.textContent = '';
        finalTranscript = '';

        startBtn.style.display = 'inline-block';
        stopBtn.style.display = 'none';
        nextBtn.style.display = 'none';
    }

    startBtn.addEventListener('click', () => {
        finalTranscript = '';
        recognition.start();
        startBtn.style.display = 'none';
        stopBtn.style.display = 'inline-block';
    });

    stopBtn.addEventListener('click', () => {
        recognition.stop();
        submitAnswer();
    });

    nextBtn.addEventListener('click', () => {
        loadQuestion(currentQuestionIndex + 1);
    });

    function submitAnswer() {
        stopBtn.disabled = true;
        stopBtn.textContent = "Submitting...";

        const questionId = QUESTIONS[currentQuestionIndex].id;

        fetch('/submit_answer', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                session_id: SESSION_ID,
                question_id: questionId,
                answer_text: finalTranscript || "(No answer provided)"
            })
        })
        .then(response => response.json())
        .then(data => {
            stopBtn.style.display = 'none';
            stopBtn.textContent = "Stop & Submit";
            stopBtn.disabled = false;
            nextBtn.style.display = 'inline-block';
        })
        .catch(err => {
            console.error("Error submitting answer:", err);
            stopBtn.disabled = false;
            stopBtn.textContent = "Stop & Submit";
            alert("Error submitting answer. Please try again.");
        });
    }

    // Proctoring Logic
    function startProctoring() {
        setInterval(() => {
            captureAndSendFrame();
        }, 3000); // Check every 3 seconds
    }

    function captureAndSendFrame() {
        const canvas = document.createElement('canvas');
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        const context = canvas.getContext('2d');
        context.drawImage(video, 0, 0, canvas.width, canvas.height);

        const dataURL = canvas.toDataURL('image/jpeg', 0.5); // Compress to 0.5 quality

        fetch('/proctor_frame', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                session_id: SESSION_ID,
                image: dataURL
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.flags && data.flags.length > 0) {
                warningsDiv.innerHTML = data.flags.map(f => `<div><i class="fas fa-exclamation-triangle"></i> ${f}</div>`).join('');
            } else {
                warningsDiv.innerHTML = '';
            }
        })
        .catch(err => console.error("Proctoring error", err));
    }
});
