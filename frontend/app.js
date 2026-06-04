// ChatInsight - Grok UI Controller & API Integration

document.addEventListener('DOMContentLoaded', () => {
    // === Particle Background (Grok-style) ===
    const canvas = document.getElementById('particle-canvas');
    const ctx = canvas.getContext('2d');

    function resizeCanvas() {
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;
    }
    resizeCanvas();
    window.addEventListener('resize', resizeCanvas);

    const particles = [];
    for (let i = 0; i < 80; i++) {
        particles.push({
            x: Math.random() * canvas.width,
            y: Math.random() * canvas.height,
            size: Math.random() * 1.4 + 0.3,
            opacity: Math.random() * 0.5 + 0.1,
            speedX: (Math.random() - 0.5) * 0.18,
            speedY: (Math.random() - 0.5) * 0.18,
            twinkleSpeed: Math.random() * 0.008 + 0.003,
            twinkleOffset: Math.random() * Math.PI * 2
        });
    }

    let frame = 0;
    function animateParticles() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        frame++;
        for (const p of particles) {
            p.x += p.speedX;
            p.y += p.speedY;
            if (p.x < -2) p.x = canvas.width + 2;
            if (p.x > canvas.width + 2) p.x = -2;
            if (p.y < -2) p.y = canvas.height + 2;
            if (p.y > canvas.height + 2) p.y = -2;
            const twinkle = Math.sin(frame * p.twinkleSpeed + p.twinkleOffset);
            const alpha = Math.max(0.05, p.opacity + twinkle * 0.12);
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(255, 255, 255, ${alpha})`;
            ctx.fill();
        }
        requestAnimationFrame(animateParticles);
    }
    animateParticles();

    // === UI Elements ===
    const sidebarHistoryList = document.getElementById('sidebar-history-list');
    const profileWidget = document.getElementById('profile-widget');
    const authModal = document.getElementById('auth-modal');
    const closeAuthBtn = document.getElementById('btn-close-auth');
    const authTabs = document.querySelectorAll('.auth-tab-btn');
    const authPanels = document.querySelectorAll('.auth-panel');
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const userDisplayName = document.getElementById('user-display-name');
    const userDisplayEmail = document.getElementById('user-display-email');
    const avatarInitials = document.getElementById('avatar-initials');

    // Main workspace elements
    const currentChatTitle = document.getElementById('current-chat-title');
    const toggleDashboardBtn = document.getElementById('btn-toggle-dashboard');
    const closeDrawerBtn = document.getElementById('btn-close-drawer');
    const analyticsDrawer = document.getElementById('analytics-drawer');
    const newChatBtn = document.getElementById('btn-new-chat');

    // Chat views
    const welcomeScreen = document.getElementById('welcome-screen');
    const conversationStream = document.getElementById('conversation-stream');
    const conversationMessageList = document.getElementById('conversation-message-list');
    const activeChatInputBar = document.getElementById('active-chat-input-bar');

    // Handle copying and downloading messages
    conversationMessageList.addEventListener('click', (e) => {
        const copyBtn = e.target.closest('.copy-btn');
        if (copyBtn) {
            const wrapper = copyBtn.closest('.grok-msg-wrapper');
            const textElement = wrapper.querySelector('.grok-msg-text');
            const textToCopy = textElement.innerText;
            navigator.clipboard.writeText(textToCopy).then(() => {
                const icon = copyBtn.querySelector('i');
                const origClass = icon.className;
                icon.className = 'fa-solid fa-check text-success';
                setTimeout(() => { icon.className = origClass; }, 2000);
            }).catch(err => console.error("Could not copy text: ", err));
        }

        const downloadBtn = e.target.closest('.download-btn');
        if (downloadBtn) {
            const wrapper = downloadBtn.closest('.grok-msg-wrapper');
            const textElement = wrapper.querySelector('.grok-msg-text');
            
            const icon = downloadBtn.querySelector('i');
            const origClass = icon.className;
            icon.className = 'fa-solid fa-spinner fa-spin';
            
            // Add a temporary class to force black text & white background on the live element
            textElement.classList.add('pdf-exporting');
            
            const opt = {
                margin: 10,
                filename: 'chat_analysis_report.pdf',
                image: { type: 'jpeg', quality: 0.98 },
                html2canvas: { scale: 3, useCORS: true, ignoreElements: (el) => el.tagName === 'CANVAS' },
                jsPDF: { unit: 'mm', format: 'a4', orientation: 'portrait' },
                pagebreak: {
                    mode: ['avoid-all', 'css', 'legacy'],
                    avoid: ['tr', 'td', 'th', 'thead', 'h1', 'h2', 'h3', 'h4', 'pre', 'ul', 'ol']
                }
            };
            
            html2pdf().set(opt).from(textElement).save().then(() => {
                // Restore dark mode immediately after capture
                textElement.classList.remove('pdf-exporting');
                icon.className = 'fa-solid fa-check text-success';
                setTimeout(() => { icon.className = origClass; }, 2000);
            }).catch(err => {
                textElement.classList.remove('pdf-exporting');
                console.error("Could not generate PDF: ", err);
                icon.className = origClass;
            });
        }
    });

    // Central search pill & connectors
    const centralQueryInput = document.getElementById('central-query-input');
    const centralQuerySubmitBtn = document.getElementById('central-query-submit-btn');
    const queryFileUploadBtn = document.getElementById('query-file-upload-btn');
    const welcomeChatFile = document.getElementById('welcome-chat-file');

    // Simulator RAG query
    const simulatorUserQuery = document.getElementById('simulator-user-query');
    const btnSubmitSimulator = document.getElementById('btn-submit-simulator');

    // Drawer widgets
    const drawerClientName = document.getElementById('drawer-client-name');
    const drawerClientIssue = document.getElementById('drawer-client-issue');
    const drawerClientUrgency = document.getElementById('drawer-client-urgency');
    const drawerAiSummary = document.getElementById('drawer-ai-summary');
    const drawerTopicsList = document.getElementById('drawer-topics-list');
    const drawerAlertsList = document.getElementById('drawer-alerts-list');
    const drawerSourcesList = document.getElementById('drawer-sources-list');

    // Sentiment elements
    const dSentPos = document.getElementById('d-sent-pos');
    const dSentNeu = document.getElementById('d-sent-neu');
    const dSentNeg = document.getElementById('d-sent-neg');
    const dSentPosLbl = document.getElementById('d-sent-pos-lbl');
    const dSentNeuLbl = document.getElementById('d-sent-neu-lbl');
    const dSentNegLbl = document.getElementById('d-sent-neg-lbl');

    // Chart variables
    let volumeChart = null;
    let peakChart = null;
    let loadedSessions = [];
    let activeSession = null;

    // === Startup Setup ===
    // Load local auth credentials
    if (localStorage.getItem('user_email')) {
        userDisplayEmail.textContent = localStorage.getItem('user_email');
        const emailPrefix = localStorage.getItem('user_email').split('@')[0];
        const nameParts = emailPrefix.split('.');
        const displayName = nameParts.map(p => p.charAt(0).toUpperCase() + p.slice(1)).join(' ');
        userDisplayName.textContent = displayName;
        avatarInitials.textContent = displayName.split(' ').map(n => n.charAt(0)).join('').substring(0, 2).toUpperCase();
    }

    // Load saved history
    try {
        const savedHistory = localStorage.getItem('chat_history');
        if (savedHistory) {
            loadedSessions = JSON.parse(savedHistory);
            renderSidebarHistory(loadedSessions, "Saved Sessions");
        }
    } catch (e) { console.error("Could not load history", e); }

    // ==========================================================
    // TYPEWRITER PLACEHOLDER ANIMATION (Grok-style)
    // ==========================================================
    const placeholders = [
        "What do you want to know?",
        "How can I help you today?",
        "Upload support logs using the plus button...",
        "Ask questions from your knowledge store..."
    ];

    let placeholderIndex = 0;
    let charIndex = 0;
    let isDeleting = false;
    let typewriterTimeout = null;

    function typewriterEffect() {
        const currentText = placeholders[placeholderIndex];

        if (!isDeleting) {
            // Typing forward â€” one character at a time
            charIndex++;
            centralQueryInput.placeholder = currentText.substring(0, charIndex);

            if (charIndex === currentText.length) {
                // Fully typed â€” pause before starting to delete
                isDeleting = true;
                typewriterTimeout = setTimeout(typewriterEffect, 1800);
            } else {
                typewriterTimeout = setTimeout(typewriterEffect, 55);
            }
        } else {
            // Deleting â€” faster than typing
            charIndex--;
            centralQueryInput.placeholder = currentText.substring(0, charIndex);

            if (charIndex === 0) {
                // Fully erased â€” move to next phrase
                isDeleting = false;
                placeholderIndex = (placeholderIndex + 1) % placeholders.length;
                typewriterTimeout = setTimeout(typewriterEffect, 400);
            } else {
                typewriterTimeout = setTimeout(typewriterEffect, 30);
            }
        }
    }

    // Kick off the animation
    typewriterEffect();

    // ==========================================================
    // AUTHENTICATION MODAL & GROQ KEY LOGIC
    // ==========================================================
    profileWidget.addEventListener('click', () => {
        authModal.classList.remove('hidden');
    });

    closeAuthBtn.addEventListener('click', () => {
        authModal.classList.add('hidden');
    });

    authModal.addEventListener('click', (e) => {
        if (e.target === authModal) authModal.classList.add('hidden');
    });

    authTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            authTabs.forEach(t => t.classList.remove('active'));
            authPanels.forEach(p => p.classList.add('hidden'));

            tab.classList.add('active');
            const targetPanel = tab.getAttribute('data-auth');
            document.getElementById(targetPanel).classList.remove('hidden');
        });
    });

    const handleAuthSuccess = (email) => {
        localStorage.setItem('user_email', email);

        userDisplayEmail.textContent = email;
        const emailPrefix = email.split('@')[0];
        const nameParts = emailPrefix.split('.');
        const displayName = nameParts.map(p => p.charAt(0).toUpperCase() + p.slice(1)).join(' ');
        userDisplayName.textContent = displayName;
        avatarInitials.textContent = displayName.split(' ').map(n => n.charAt(0)).join('').substring(0, 2).toUpperCase();

        authModal.classList.add('hidden');
        alert('Credentials updated successfully!');
    };

    loginForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const email = document.getElementById('login-email').value;
        handleAuthSuccess(email);
    });

    registerForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const email = document.getElementById('reg-email').value;
        handleAuthSuccess(email);
    });

    // ==========================================================
    // WORKSPACE SIDEBAR & DRAWER TOGGLES
    // ==========================================================
    toggleDashboardBtn.addEventListener('click', () => {
        analyticsDrawer.classList.toggle('hidden');
        if (!analyticsDrawer.classList.contains('hidden')) {
            setTimeout(() => {
                if (volumeChart) volumeChart.resize();
                if (peakChart) peakChart.resize();
            }, 100);
        }
    });

    closeDrawerBtn.addEventListener('click', () => {
        analyticsDrawer.classList.add('hidden');
    });

    newChatBtn.addEventListener('click', () => {
        welcomeScreen.classList.remove('hidden');
        conversationStream.classList.add('hidden');
        activeChatInputBar.classList.add('hidden');
        conversationMessageList.innerHTML = '';
        currentChatTitle.textContent = "Chat Analyst";
        centralQueryInput.value = '';
        activeSession = null;
        
        // Remove active state from all history items since we are on the new chat screen
        document.querySelectorAll('.history-item').forEach(hi => hi.classList.remove('active'));
    });

    const historySearchInput = document.getElementById('history-search-input');
    if (historySearchInput) {
        historySearchInput.addEventListener('input', (e) => {
            const term = e.target.value.toLowerCase();
            document.querySelectorAll('.history-item').forEach(item => {
                if (item.classList.contains('empty-history')) return;
                const text = item.querySelector('strong').textContent.toLowerCase();
                if (text.includes(term)) {
                    item.style.display = '';
                } else {
                    item.style.display = 'none';
                }
            });
        });
    }

    // ==========================================================
    // MODEL DROPDOWN SELECTOR (Low, Fast, Expert)
    // ==========================================================
    const modelDropdown = document.getElementById('model-dropdown');
    const modelDropdownMenu = document.getElementById('model-dropdown-menu');
    const currentModelText = document.getElementById('current-model-text');
    const modelOptions = document.querySelectorAll('.model-option');

    modelDropdown.addEventListener('click', (e) => {
        e.stopPropagation();
        modelDropdownMenu.classList.toggle('hidden');
    });

    modelOptions.forEach(option => {
        option.addEventListener('click', (e) => {
            e.stopPropagation();
            const value = option.getAttribute('data-value');
            currentModelText.textContent = value;
            
            // Update active styling
            modelOptions.forEach(opt => opt.classList.remove('active'));
            option.classList.add('active');
            
            modelDropdownMenu.classList.add('hidden');
        });
    });

    // Close dropdown menu when clicking anywhere else
    document.addEventListener('click', () => {
        if (modelDropdownMenu) {
            modelDropdownMenu.classList.add('hidden');
        }
    });

    // ==========================================================
    // INGESTION PROCESS (FILE & PASTE)
    // ==========================================================
    welcomeChatFile.addEventListener('change', () => {
        if (welcomeChatFile.files.length > 0) {
            const file = welcomeChatFile.files[0];
            const ext = file.name.split('.').pop().toLowerCase();

            if (ext === 'txt') {
                uploadChatLog(file);
            } else if (['pdf', 'md', 'csv'].includes(ext)) {
                uploadKnowledgeBase(file);
            } else {
                alert("Unsupported file format. Use .txt for chat logs, or .pdf, .md, .csv for knowledge bases.");
            }
        }
    });

    // Show send arrow on central pill when typing
    centralQueryInput.addEventListener('input', () => {
        const text = centralQueryInput.value.trim();
        if (text) {
            centralQuerySubmitBtn.classList.remove('hidden');
        } else {
            centralQuerySubmitBtn.classList.add('hidden');
        }
    });

    // Process pasted log or mock query
    centralQuerySubmitBtn.addEventListener('click', () => submitCentralQuery());
    centralQueryInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') submitCentralQuery();
    });

    function submitCentralQuery() {
        const text = centralQueryInput.value.trim();
        if (!text) return;
        
        // Always route to the live QA Sandbox analysis for text input
        startMockRAGSession(text);
    }

    // ==========================================================
    // CHARTS INITIALIZATION
    // ==========================================================
    const renderCharts = (trendData, hourlyData) => {
        const volumeCtx = document.getElementById('volumeTrendChart').getContext('2d');
        const peakCtx = document.getElementById('peakHoursChart').getContext('2d');

        if (volumeChart) volumeChart.destroy();
        if (peakChart) peakChart.destroy();

        Chart.defaults.color = '#777';
        Chart.defaults.borderColor = 'rgba(255, 255, 255, 0.03)';

        volumeChart = new Chart(volumeCtx, {
            type: 'line',
            data: {
                labels: trendData.labels || ['1', '2', '3', '4', '5'],
                datasets: [
                    {
                        label: 'Client Inbound',
                        data: trendData.inbound || [0, 0, 0, 0, 0],
                        borderColor: '#a855f7',
                        backgroundColor: 'rgba(168, 85, 247, 0.03)',
                        tension: 0.25,
                        fill: true
                    },
                    {
                        label: 'Bot Outbound',
                        data: trendData.outbound || [0, 0, 0, 0, 0],
                        borderColor: '#10b981',
                        backgroundColor: 'rgba(16, 185, 129, 0.03)',
                        tension: 0.25,
                        fill: true
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { grid: { display: false } },
                    y: { beginAtZero: true }
                }
            }
        });

        peakChart = new Chart(peakCtx, {
            type: 'bar',
            data: {
                labels: hourlyData.labels || Array.from({ length: 24 }, (_, i) => `${i}:00`),
                datasets: [{
                    label: 'Client Queries',
                    data: hourlyData.counts || Array(24).fill(0),
                    backgroundColor: '#38bdf8',
                    borderRadius: 3
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { grid: { display: false } },
                    y: { beginAtZero: true }
                }
            }
        });
    };

    renderCharts({}, {});

    // ==========================================================
    // MARKDOWN RENDERER â€” converts Groq bot markdown to clean HTML
    // ==========================================================
    function renderMarkdown(text) {
        if (typeof marked === 'undefined') return text.replace(/\n/g, '<br>');
        // Configure marked for safe, clean output
        marked.setOptions({ breaks: true, gfm: true });
        return marked.parse(text);
    }

    // ==========================================================
    // API ENDPOINT POSTS
    // ==========================================================
    async function uploadChatLog(file) {
        document.getElementById('status-text').textContent = "Parsing Log...";
        const formData = new FormData();
        formData.append("file", file);

        try {
            const response = await fetch('/api/analyze-chat', {
                method: 'POST',
                body: formData
            });
            const data = await response.json();
            handleParseResponse(data, file.name);
        } catch (err) {
            console.error(err);
            document.getElementById('status-text').textContent = "Idle";
            alert("Error sending file to server. Verify server is running.");
        }
    }

    async function submitChatText(text) {
        document.getElementById('status-text').textContent = "Parsing Log...";
        const formData = new FormData();
        formData.append("chat_text", text);

        try {
            const response = await fetch('/api/analyze-chat', {
                method: 'POST',
                body: formData
            });
            const data = await response.json();
            handleParseResponse(data, "Pasted Log");
        } catch (err) {
            console.error(err);
            document.getElementById('status-text').textContent = "Idle";
            alert("Error parsing text log. Verify server is running.");
        }
    }

    async function uploadKnowledgeBase(file) {
        document.getElementById('status-text').textContent = "Vectorizing KB...";
        const formData = new FormData();
        formData.append("file", file);

        try {
            const response = await fetch('/api/upload-kb', {
                method: 'POST',
                body: formData
            });
            const data = await response.json();
            document.getElementById('status-text').textContent = "Idle";
            if (data.status === "success") {
                alert(`Successfully vectorized & loaded Knowledge Base: ${file.name}`);
            }
        } catch (err) {
            console.error(err);
            document.getElementById('status-text').textContent = "Idle";
            alert("Error uploading knowledge base to vector database.");
        }
    }

    // ==========================================================
    // RESPONSE RENDERING
    // ==========================================================
    function handleParseResponse(data, sourceName) {
        document.getElementById('status-text').textContent = "Ready";
        if (data.status !== "success") {
            alert("Could not parse WhatsApp log.");
            return;
        }

        welcomeScreen.classList.add('hidden');
        conversationStream.classList.remove('hidden');
        activeChatInputBar.classList.remove('hidden');
        currentChatTitle.textContent = sourceName;

        loadedSessions = data.sessions || [];
        localStorage.setItem('chat_history', JSON.stringify(loadedSessions));
        renderSidebarHistory(data.sessions, sourceName);

        if (loadedSessions.length > 0) {
            loadSessionThread(loadedSessions[0]);
        } else {
            renderConversationMock(data);
            populateDrawerStats(data);
        }
    }

    function renderSidebarHistory(sessions, sourceName) {
        sidebarHistoryList.innerHTML = '';
        if (sessions.length === 0) {
            const emptyItem = document.createElement('div');
            emptyItem.className = 'history-item empty-history';
            emptyItem.innerHTML = `<p>Parsed: ${sourceName}</p>`;
            sidebarHistoryList.appendChild(emptyItem);
            return;
        }

        sessions.forEach((sess, idx) => {
            const item = document.createElement('div');
            // Only highlight if this session is the active one
            const isActive = activeSession && activeSession === sess;
            item.className = `history-item ${isActive ? 'active' : ''}`;
            item.setAttribute('data-index', idx);
            item.innerHTML = `
                <div style="display: flex; justify-content: space-between; align-items: center; width: 100%;">
                    <div>
                        <strong style="display:block; margin-bottom: 2px;">${sess.client_name || 'Client Thread'}</strong>
                        <span class="session-time">${sess.date || ''}</span>
                    </div>
                    <button class="delete-history-btn" title="Delete Chat">
                        <i class="fa-solid fa-trash"></i>
                    </button>
                </div>
            `;

            const deleteBtn = item.querySelector('.delete-history-btn');
            deleteBtn.addEventListener('click', (e) => {
                e.stopPropagation();
                loadedSessions.splice(idx, 1);
                localStorage.setItem('chat_history', JSON.stringify(loadedSessions));
                
                if (activeSession === sess) {
                    if (loadedSessions.length > 0) {
                        const nextSession = loadedSessions[0];
                        welcomeScreen.classList.add('hidden');
                        conversationStream.classList.remove('hidden');
                        activeChatInputBar.classList.remove('hidden');
                        currentChatTitle.textContent = nextSession.client_name || "Chat Analyst";
                        loadSessionThread(nextSession);
                    } else {
                        activeSession = null;
                        welcomeScreen.classList.remove('hidden');
                        conversationStream.classList.add('hidden');
                        activeChatInputBar.classList.add('hidden');
                        conversationMessageList.innerHTML = '';
                        currentChatTitle.textContent = "Chat Analyst";
                        centralQueryInput.value = '';
                    }
                }
                renderSidebarHistory(loadedSessions, "Saved Sessions");
            });

            item.addEventListener('click', () => {
                document.querySelectorAll('.history-item').forEach(hi => hi.classList.remove('active'));
                item.classList.add('active');
                
                // Switch away from welcome screen
                welcomeScreen.classList.add('hidden');
                conversationStream.classList.remove('hidden');
                activeChatInputBar.classList.remove('hidden');
                currentChatTitle.textContent = sess.client_name || "Chat Analyst";
                
                loadSessionThread(sess);
            });

            sidebarHistoryList.appendChild(item);
        });
    }

    function loadSessionThread(session) {
        activeSession = session;
        conversationMessageList.innerHTML = '';

        if (!session.messages || session.messages.length === 0) return;

        session.messages.forEach(msg => {
            const wrapper = document.createElement('div');
            wrapper.className = 'grok-msg-wrapper';

            const isBot = msg.sender.toLowerCase().includes('bot') || msg.sender.toLowerCase().includes('support');
            const senderLabel = isBot ? 'Chatbot' : (session.client_name || 'Client');

            let textHtml = msg.message;
            let sentimentClass = "";

            if (msg.sentiment === "positive") sentimentClass = "highlight-sentiment-pos";
            if (msg.sentiment === "negative") sentimentClass = "highlight-sentiment-neg";

            if (msg.pii_matches && msg.pii_matches.length > 0) {
                msg.pii_matches.forEach(pii => {
                    textHtml = textHtml.replace(pii, `<span class="highlight-pii" title="PII Leak flagged">${pii}</span>`);
                });
            }

            if (msg.restricted_matches && msg.restricted_matches.length > 0) {
                msg.restricted_matches.forEach(kw => {
                    textHtml = textHtml.replace(kw, `<span class="highlight-keyword" title="Restricted Keyword Alert">${kw}</span>`);
                });
            }

            if (isBot) {
                wrapper.innerHTML = `
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <span class="grok-msg-header">${senderLabel}</span>
                        <div>
                            <button class="copy-btn" title="Copy text"><i class="fa-regular fa-copy"></i></button>
                            <button class="download-btn" title="Download PDF"><i class="fa-solid fa-download"></i></button>
                        </div>
                    </div>
                    <div class="grok-msg-text bot-markdown-body ${sentimentClass}">${renderMarkdown(textHtml)}</div>
                    <span class="grok-msg-meta">${msg.time || ''}</span>
                `;
            } else {
                wrapper.innerHTML = `
                    <span class="grok-msg-header">${senderLabel}</span>
                    <div class="grok-msg-text ${sentimentClass}">${textHtml}</div>
                    <span class="grok-msg-meta">${msg.time || ''}</span>
                `;
            }
            conversationMessageList.appendChild(wrapper);
        });

        conversationStream.scrollTop = conversationStream.scrollHeight;
        populateDrawerStats(session);
        triggerThreadSummary(session);
    }

    function renderConversationMock(data) {
        conversationMessageList.innerHTML = '';
        const wrapper = document.createElement('div');
        wrapper.className = 'grok-msg-wrapper';
        wrapper.innerHTML = `
            <span class="grok-msg-header">System Notice</span>
            <div class="grok-msg-text">Parsing complete, but no detailed thread messages were extracted. Check logs formatting.</div>
        `;
        conversationMessageList.appendChild(wrapper);
    }

    function populateDrawerStats(session) {
        drawerClientName.textContent = session.client_name || 'Anonymous';
        drawerClientIssue.textContent = session.client_issue || 'General Inquiry';
        drawerClientUrgency.textContent = session.urgency || 'None';

        drawerTopicsList.innerHTML = '';
        if (session.topics && session.topics.length > 0) {
            session.topics.forEach(t => {
                const badge = document.createElement('span');
                badge.className = 'topic-badge';
                badge.textContent = t;
                drawerTopicsList.appendChild(badge);
            });
        } else {
            drawerTopicsList.innerHTML = '<span class="placeholder-text">None</span>';
        }

        drawerAlertsList.innerHTML = '';
        let hasAlerts = false;

        if (session.compliance_alerts && session.compliance_alerts.length > 0) {
            hasAlerts = true;
            session.compliance_alerts.forEach(alertItem => {
                const div = document.createElement('div');
                div.className = 'compliance-alert';
                div.innerHTML = `
                    <div class="alert-text">
                        <h5>${alertItem.type} Flag</h5>
                        <p>Detected match: <span class="alert-match">${alertItem.match}</span> in conversation</p>
                    </div>
                `;
                drawerAlertsList.appendChild(div);
            });
        }

        if (!hasAlerts) {
            drawerAlertsList.innerHTML = `
                <div class="empty-alerts">
                    <i class="fa-solid fa-shield-cat"></i>
                    <p>No PII leaks or restricted words detected.</p>
                </div>
            `;
        }

        const sent = session.sentiment || { positive: 33, neutral: 34, negative: 33 };
        const total = (sent.positive || 0) + (sent.neutral || 0) + (sent.negative || 0) || 1;
        const posPct = Math.round(((sent.positive || 0) / total) * 100);
        const neuPct = Math.round(((sent.neutral || 0) / total) * 100);
        const negPct = Math.round(((sent.negative || 0) / total) * 100);

        dSentPos.style.width = `${posPct}%`;
        dSentNeu.style.width = `${neuPct}%`;
        dSentNeg.style.width = `${negPct}%`;

        dSentPosLbl.textContent = `${posPct}%`;
        dSentNeuLbl.textContent = `${neuPct}%`;
        dSentNegLbl.textContent = `${negPct}%`;

        if (session.trends && session.peak_hours) {
            renderCharts(session.trends, session.peak_hours);
        }
    }

    // ==========================================================
    // GROQ AI GENERATION & RAG SIMULATION
    // ==========================================================
    async function triggerThreadSummary(session) {
        drawerAiSummary.innerHTML = '<p class="placeholder-text">Generating Summary with Groq...</p>';

        // Remove any old chatbot summary message if it exists
        const oldMsg = document.getElementById('chat-analyst-summary-msg');
        if (oldMsg) oldMsg.remove();

        // Append a new chatbot message with a typing indicator inside the chat stream
        const botMsgWrapper = document.createElement('div');
        botMsgWrapper.className = 'grok-msg-wrapper';
        botMsgWrapper.id = 'chat-analyst-summary-msg';
        botMsgWrapper.innerHTML = `
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <span class="grok-msg-header">Chatbot Analyst</span>
                <div>
                    <button class="copy-btn" title="Copy text"><i class="fa-regular fa-copy"></i></button>
                    <button class="download-btn" title="Download PDF"><i class="fa-solid fa-download"></i></button>
                </div>
            </div>
            <div class="grok-msg-text">
                <div class="typing-indicator">
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                </div>
            </div>
            <span class="grok-msg-meta">Analyzing...</span>
        `;
        conversationMessageList.appendChild(botMsgWrapper);
        conversationStream.scrollTop = conversationStream.scrollHeight;

        const conversationText = session.messages.map(m => `[${m.time}] ${m.sender}: ${m.message}`).join('\n');

        try {
            const response = await fetch('/api/summarize-thread', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    chat_log: conversationText
                })
            });
            const data = await response.json();
            const summaryMsg = document.getElementById('chat-analyst-summary-msg');

            if (response.ok) {
                if (summaryMsg) {
                    summaryMsg.querySelector('.grok-msg-text').innerHTML = renderMarkdown(data.summary);
                    summaryMsg.querySelector('.grok-msg-text').classList.add('bot-markdown-body');
                    summaryMsg.querySelector('.grok-msg-meta').textContent = "Now";
                }
                drawerAiSummary.innerHTML = renderMarkdown(data.summary);
            } else {
                const errMsg = `<span class="text-danger">Failed to generate AI analysis: ${data.detail || 'Summary request failed'}</span>`;
                drawerAiSummary.innerHTML = `<p class="placeholder-text text-danger">Error: ${data.detail || 'Summary request failed'}</p>`;
                if (summaryMsg) {
                    summaryMsg.querySelector('.grok-msg-text').innerHTML = errMsg;
                    summaryMsg.querySelector('.grok-msg-meta').textContent = "Error";
                }
            }
        } catch (err) {
            console.error(err);
            drawerAiSummary.innerHTML = '<p class="placeholder-text text-danger">Network Error generating summary.</p>';
            const summaryMsg = document.getElementById('chat-analyst-summary-msg');
            if (summaryMsg) {
                summaryMsg.querySelector('.grok-msg-text').innerHTML = `<span class="text-danger">Network Error generating summary.</span>`;
                summaryMsg.querySelector('.grok-msg-meta').textContent = "Error";
            }
        }
        conversationStream.scrollTop = conversationStream.scrollHeight;
    }

    // Setup RAG simulator queries
    btnSubmitSimulator.addEventListener('click', () => submitRAGQuery());
    simulatorUserQuery.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') submitRAGQuery();
    });

    async function submitRAGQuery() {
        const queryText = simulatorUserQuery.value.trim();

        if (!queryText) return;

        const userMsgWrapper = document.createElement('div');
        userMsgWrapper.className = 'grok-msg-wrapper';
        const nowTime = new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
        userMsgWrapper.innerHTML = `
            <span class="grok-msg-header">Test User</span>
            <div class="grok-msg-text">${queryText}</div>
            <span class="grok-msg-meta">${nowTime}</span>
        `;
        conversationMessageList.appendChild(userMsgWrapper);
        simulatorUserQuery.value = '';
        conversationStream.scrollTop = conversationStream.scrollHeight;

        if (!activeSession) {
            const today = new Date().toLocaleDateString();
            const sessionName = queryText.length > 32 ? queryText.substring(0, 32) + "..." : queryText;
            activeSession = {
                client_name: sessionName,
                date: today,
                messages: [],
                client_issue: "Manual Query",
                client_urgency: "Low",
                agent_summary: "Simulated chat session."
            };
            loadedSessions.unshift(activeSession);
            currentChatTitle.textContent = sessionName;
        }

        activeSession.messages.push({
            sender: "Test User",
            message: queryText,
            time: nowTime
        });

        const botLoadingWrapper = document.createElement('div');
        botLoadingWrapper.className = 'grok-msg-wrapper';
        botLoadingWrapper.id = 'temp-bot-loading';
        botLoadingWrapper.innerHTML = `
            <span class="grok-msg-header">Simulated Bot</span>
            <div class="grok-msg-text">
                <div class="typing-indicator">
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                </div>
            </div>
        `;
        conversationMessageList.appendChild(botLoadingWrapper);
        conversationStream.scrollTop = conversationStream.scrollHeight;

        try {
            const response = await fetch('/api/query-rag', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    question: queryText,
                    session_id: activeSession ? activeSession.client_name : "default_sim"
                })
            });
            const data = await response.json();

            document.getElementById('temp-bot-loading').remove();

            if (response.ok) {
                const botMsgWrapper = document.createElement('div');
                botMsgWrapper.className = 'grok-msg-wrapper';
                const botTime = new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
                botMsgWrapper.innerHTML = `
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <span class="grok-msg-header">Simulated Bot</span>
                        <div>
                            <button class="copy-btn" title="Copy text"><i class="fa-regular fa-copy"></i></button>
                            <button class="download-btn" title="Download PDF"><i class="fa-solid fa-download"></i></button>
                        </div>
                    </div>
                    <div class="grok-msg-text bot-markdown-body highlight-sentiment-pos">${renderMarkdown(data.answer)}</div>
                    <span class="grok-msg-meta">${botTime}</span>
                `;
                conversationMessageList.appendChild(botMsgWrapper);

                if (activeSession) {
                    activeSession.messages.push({
                        sender: "Simulated Bot",
                        message: data.answer,
                        time: botTime,
                        sentiment: "positive"
                    });
                    localStorage.setItem('chat_history', JSON.stringify(loadedSessions));
                    renderSidebarHistory(loadedSessions, "Sandbox");
                }

                drawerSourcesList.innerHTML = '';
                if (data.sources && data.sources.length > 0) {
                    data.sources.forEach(src => {
                        const chunk = document.createElement('div');
                        chunk.className = 'retrieved-chunk';
                        chunk.innerHTML = `
                            <div class="retrieved-chunk-meta">Source: ${src.source}</div>
                            <p>${src.content}</p>
                        `;
                        drawerSourcesList.appendChild(chunk);
                    });
                } else {
                    drawerSourcesList.innerHTML = '<p class="placeholder-text">No sources returned.</p>';
                }
            } else {
                const errorWrapper = document.createElement('div');
                errorWrapper.className = 'grok-msg-wrapper';
                errorWrapper.innerHTML = `
                    <span class="grok-msg-header">Simulated Bot</span>
                    <div class="grok-msg-text text-danger">Error: ${data.detail || 'RAG query failed'}</div>
                `;
                conversationMessageList.appendChild(errorWrapper);
            }
        } catch (err) {
            console.error(err);
            document.getElementById('temp-bot-loading').remove();
            alert("RAG query failed. Verify backend server is active.");
        }

        conversationStream.scrollTop = conversationStream.scrollHeight;
    }

    // Handle entering queries or logs directly into the central query pill
    function startMockRAGSession(queryText) {
        welcomeScreen.classList.add('hidden');
        conversationMessageList.innerHTML = '';
        conversationStream.classList.remove('hidden');
        activeChatInputBar.classList.remove('hidden');
        const sessionName = queryText.length > 32 ? queryText.substring(0, 32) + "..." : queryText;
        currentChatTitle.textContent = sessionName;

        activeSession = {
            client_name: sessionName,
            date: new Date().toLocaleDateString(),
            client_issue: "Direct Query Simulation",
            urgency: "None",
            topics: ["General Query"],
            sentiment: { positive: 100, neutral: 0, negative: 0 },
            messages: [],
            trends: { labels: ["Now"], inbound: [1], outbound: [1] },
            peak_hours: { labels: ["Now"], counts: [1] }
        };

        loadedSessions.unshift(activeSession);
        localStorage.setItem('chat_history', JSON.stringify(loadedSessions));
        renderSidebarHistory(loadedSessions, "QA Sandbox");
        populateDrawerStats(activeSession);

        simulatorUserQuery.value = queryText;
        submitRAGQuery();
    }
});
