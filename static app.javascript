// Update current time
function updateTime() {
    const now = new Date();
    const options = { 
        weekday: 'long', 
        year: 'numeric', 
        month: 'long', 
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    };
    document.getElementById('currentTime').textContent = now.toLocaleDateString('ar-EG', options);
}
setInterval(updateTime, 1000);
updateTime();

// Tab management
function showTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Show selected tab
    document.getElementById(tabName + '-tab').classList.add('active');
    
    // Update menu items
    document.querySelectorAll('.menu-item').forEach(item => {
        item.classList.remove('active');
    });
    document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
}

// Event listeners for menu
document.querySelectorAll('.menu-item').forEach(item => {
    item.addEventListener('click', function(e) {
        e.preventDefault();
        const tab = this.getAttribute('data-tab');
        showTab(tab);
    });
});

// Show extract tab
function showExtractTab() {
    showTab('extract');
}

// Show reports tab
function showReports() {
    showTab('reports');
}

// Start data extraction
let progressInterval;

async function startExtraction() {
    const btn = document.getElementById('startExtractBtn');
    const progressSection = document.getElementById('progressSection');
    const resultSection = document.getElementById('resultSection');
    
    // Reset UI
    btn.disabled = true;
    btn.innerHTML = '<span class="btn-icon">⏳</span><span>جاري البدء...</span>';
    resultSection.style.display = 'none';
    progressSection.style.display = 'block';
    
    try {
        const response = await fetch('/start_extraction', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('بدأ استخراج البيانات بنجاح', 'success');
            startProgressMonitoring();
        } else {
            showNotification(result.message, 'error');
            resetExtractButton();
        }
    } catch (error) {
        showNotification('خطأ في الاتصال بالخادم', 'error');
        resetExtractButton();
    }
}

// Monitor progress
function startProgressMonitoring() {
    progressInterval = setInterval(async () => {
        try {
            const response = await fetch('/get_progress');
            const result = await response.json();
            
            if (result.success) {
                updateProgressUI(result.progress);
                
                if (result.has_result) {
                    clearInterval(progressInterval);
                    showResults();
                }
            }
        } catch (error) {
            console.error('Error monitoring progress:', error);
        }
    }, 1000);
}

// Update progress UI
function updateProgressUI(progress) {
    const progressFill = document.getElementById('progressFill');
    const progressPercent = document.getElementById('progressPercent');
    const progressStatus = document.getElementById('progressStatus');
    const currentAction = document.getElementById('currentAction');
    
    progressFill.style.width = progress.percentage + '%';
    progressPercent.textContent = progress.percentage + '%';
    progressStatus.textContent = progress.status;
    currentAction.textContent = progress.details;
}

// Show results
async function showResults() {
    try {
        const response = await fetch('/get_results');
        const result = await response.json();
        
        if (result.success) {
            const resultSection = document.getElementById('resultSection');
            const resultStats = document.getElementById('resultStats');
            const downloadBtn = document.getElementById('downloadBtn');
            
            // Update stats
            resultStats.innerHTML = `
                <div class="stats-mini-grid">
                    <div class="stat-mini-item">
                        <div class="stat-number">${result.stats.students}</div>
                        <div class="stat-label">طالب</div>
                    </div>
                    <div class="stat-mini-item">
                        <div class="stat-number">${result.stats.teachers}</div>
                        <div class="stat-label">معلم</div>
                    </div>
                    <div class="stat-mini-item">
                        <div class="stat-number">${result.stats.classes}</div>
                        <div class="stat-label">فصل</div>
                    </div>
                </div>
                <p style="text-align: center; color: #666; margin-top: 1rem;">
                    ${result.stats.real_data ? '✅ بيانات حقيقية' : '⚠️ بيانات تجريبية'}
                </p>
            `;
            
            // Set download link
            downloadBtn.href = '/download/' + result.filename;
            
            // Show results
            resultSection.style.display = 'block';
            
            // Update dashboard stats
            updateDashboardStats(result.stats);
            
            showNotification('اكتمل استخراج البيانات بنجاح!', 'success');
            resetExtractButton();
        }
    } catch (error) {
        console.error('Error getting results:', error);
        showNotification('خطأ في الحصول على النتائج', 'error');
    }
}

// Update dashboard statistics
function updateDashboardStats(stats) {
    document.getElementById('studentsCount').textContent = stats.students;
    document.getElementById('teachersCount').textContent = stats.teachers;
    document.getElementById('classesCount').textContent = stats.classes;
    document.getElementById('statusText').textContent = stats.real_data ? 'نشط' : 'تجريبي';
}

// Reset extract button
function resetExtractButton() {
    const btn = document.getElementById('startExtractBtn');
    btn.disabled = false;
    btn.innerHTML = '<span class="btn-icon">🚀</span><span>بدء استخراج البيانات</span>';
}

// Export data function
function exportData() {
    showExtractTab();
}

// Notification system
function showNotification(message, type) {
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 5000);
}

// Login form handling
document.addEventListener('DOMContentLoaded', function() {
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const btn = document.getElementById('loginBtn');
            const messageDiv = document.getElementById('message');
            
            btn.disabled = true;
            btn.innerHTML = '<span class="btn-icon">⏳</span><span>جاري الدخول...</span>';
            
            const formData = new FormData(this);
            
            try {
                const response = await fetch('/login', {
                    method: 'POST',
                    body: formData
                });
                
                const result = await response.json();
                
                if (result.success) {
                    showNotification('✅ ' + result.message, 'success');
                    setTimeout(() => {
                        window.location.href = '/dashboard';
                    }, 1500);
                } else {
                    showNotification('❌ ' + result.message, 'error');
                    btn.disabled = false;
                    btn.innerHTML = '<span class="btn-icon">🚀</span><span>دخول إلى النظام</span>';
                }
            } catch (error) {
                showNotification('❌ خطأ في الاتصال بالخادم', 'error');
                btn.disabled = false;
                btn.innerHTML = '<span class="btn-icon">🚀</span><span>دخول إلى النظام</span>';
            }
        });
    }
    
    // Add CSS for features grid
    const style = document.createElement('style');
    style.textContent = `
        .features-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 1rem;
            margin-top: 2rem;
        }
        
        .feature-item {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 0.5rem;
            padding: 1rem;
            background: rgba(67, 97, 238, 0.05);
            border-radius: 12px;
            transition: transform 0.3s ease;
            text-align: center;
        }
        
        .feature-item:hover {
            transform: translateY(-5px);
            background: rgba(67, 97, 238, 0.1);
        }
        
        .feature-icon {
            font-size: 1.5rem;
        }
        
        .actions-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-top: 1rem;
        }
        
        .action-btn {
            background: white;
            border: 2px solid #e9ecef;
            padding: 1.5rem;
            border-radius: 12px;
            cursor: pointer;
            transition: all 0.3s ease;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 0.5rem;
        }
        
        .action-btn:hover {
            border-color: #4361ee;
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }
        
        .action-icon {
            font-size: 2rem;
        }
        
        .reports-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1.5rem;
            margin-top: 2rem;
        }
        
        .report-card {
            background: white;
            padding: 2rem;
            border-radius: 15px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            text-align: center;
            transition: transform 0.3s ease;
        }
        
        .report-card:hover {
            transform: translateY(-5px);
        }
        
        .report-icon {
            font-size: 3rem;
            margin-bottom: 1rem;
        }
        
        .btn-download {
            background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
            color: white;
            padding: 1rem 2rem;
            border-radius: 12px;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            transition: all 0.3s ease;
            margin-top: 1rem;
        }
        
        .btn-download:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 25px rgba(76, 175, 80, 0.3);
        }
        
        @media (max-width: 768px) {
            .features-grid {
                grid-template-columns: repeat(2, 1fr);
            }
        }
    `;
    document.head.appendChild(style);
});