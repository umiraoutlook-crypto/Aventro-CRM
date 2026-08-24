// main.js - Simple frontend interactivity

window.openWhatsApp = function(phone) {
    if (!phone) return;
    let cleaned = phone.replace(/\D/g, ''); // strip non-digits
    // if it looks like a local number with leading zero, strip the zero
    if (cleaned.startsWith('0') && cleaned.length === 11) {
        cleaned = cleaned.substring(1);
    }
    // assume 10 digit numbers are Indian (+91)
    if (cleaned.length === 10) {
        cleaned = '91' + cleaned;
    }
    // open wa.me
    window.open('https://wa.me/' + cleaned, '_blank');
};
document.addEventListener('DOMContentLoaded', () => {
    // Add confirmation to logout
    const logoutBtn = document.querySelector('.btn-logout');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', (e) => {
            if (!confirm('Are you sure you want to log out?')) {
                e.preventDefault();
            }
        });
    }

    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => {
                alert.style.display = 'none';
            }, 300); // Wait for transition
        }, 5000);
    });

    // Mobile menu toggle
    const mobileBtn = document.getElementById('mobileMenuBtn');
    const navLinks = document.getElementById('navLinks');
    if (mobileBtn && navLinks) {
        mobileBtn.addEventListener('click', () => {
            navLinks.classList.toggle('active');
            const icon = mobileBtn.querySelector('i');
            if (navLinks.classList.contains('active')) {
                icon.classList.remove('fa-bars');
                icon.classList.add('fa-times');
            } else {
                icon.classList.remove('fa-times');
                icon.classList.add('fa-bars');
            }
        });
    }

    // Voice to Text Feature
    if (!window.location.pathname.includes('/login') && !window.location.pathname.includes('/register') && window.location.pathname !== '/') {
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        const inputs = document.querySelectorAll('input[type="text"]:not([readonly]), input[type="email"]:not([readonly]), textarea:not([readonly])');
        
        inputs.forEach(input => {
            // Wrap the input in a relative div
            const wrapper = document.createElement('div');
            wrapper.className = 'voice-input-wrapper';
            wrapper.style.position = 'relative';
            wrapper.style.display = 'flex';
            wrapper.style.width = '100%';
            
            input.parentNode.insertBefore(wrapper, input);
            wrapper.appendChild(input);
            
            // Add mic button
            const micBtn = document.createElement('button');
            micBtn.type = 'button';
            micBtn.className = 'voice-btn';
            micBtn.innerHTML = '<i class="fas fa-microphone"></i>';
            wrapper.appendChild(micBtn);
            
            // Make room for the button
            input.style.paddingRight = '40px';
            
            // Adjust position for textarea
            if (input.tagName.toLowerCase() === 'textarea') {
                micBtn.style.top = '10px';
                micBtn.style.transform = 'none';
            }
            
            let isRecording = false;
            let recognition = null;
            
            if (SpeechRecognition) {
                recognition = new SpeechRecognition();
                recognition.continuous = false;
                recognition.interimResults = false;
                
                recognition.onstart = () => {
                    isRecording = true;
                    micBtn.classList.add('recording');
                    micBtn.innerHTML = '<i class="fas fa-circle text-danger"></i>'; // recording dot
                };
                
                recognition.onresult = (event) => {
                    const transcript = event.results[0][0].transcript;
                    
                    // If input has value, append with space, else set
                    if (input.value && input.value.trim() !== '') {
                        input.value = input.value + ' ' + transcript;
                    } else {
                        input.value = transcript;
                    }
                    
                    input.dispatchEvent(new Event('input', { bubbles: true }));
                };
                
                recognition.onend = () => {
                    isRecording = false;
                    micBtn.classList.remove('recording');
                    micBtn.innerHTML = '<i class="fas fa-microphone"></i>';
                };
                
                recognition.onerror = (event) => {
                    console.error('Speech recognition error', event.error);
                    alert('Microphone error: ' + event.error + '. Ensure permissions are granted.');
                    isRecording = false;
                    micBtn.classList.remove('recording');
                    micBtn.innerHTML = '<i class="fas fa-microphone"></i>';
                };
            }
            
            micBtn.addEventListener('click', (e) => {
                e.preventDefault();
                
                if (!SpeechRecognition || !recognition) {
                    alert("Voice typing is not supported by your browser or it was blocked because you are not on a secure connection (HTTPS). On mobile phones, this feature usually requires HTTPS.");
                    return;
                }
                
                if (isRecording) {
                    recognition.stop();
                } else {
                    try {
                        recognition.start();
                    } catch (err) {
                        console.error('Failed to start recognition:', err);
                    }
                }
            });
        });
    }
});
