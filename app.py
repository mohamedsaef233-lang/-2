from flask import Flask, render_template, request, send_file, jsonify, session
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import threading
import os
from urllib.parse import urljoin
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'shuhada_karama_real_data_2024'

class RealDataScraper:
    def __init__(self):
        self.session = requests.Session()
        self.base_url = "https://ajyal.moe.gov.jo/emis/"
        self.setup_headers()
        self.is_logged_in = False
        self.progress = {"status": "", "percentage": 0}
        
    def setup_headers(self):
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'ar-EG,ar;q=0.9,en;q=0.8',
        })
    
    def update_progress(self, status, percentage):
        self.progress = {"status": status, "percentage": percentage}
        print(f"🔍 {status} - {percentage}%")
    
    def smart_login(self, username, password):
        """دخول ذكي يحاول جميع الطرق الممكنة"""
        try:
            self.update_progress("جاري الاتصال بنظام أجلال...", 10)
            
            login_url = urljoin(self.base_url, "Login.aspx")
            response = self.session.get(login_url, timeout=30)
            
            if response.status_code != 200:
                self.update_progress("فشل في الاتصال بالنظام", 0)
                return False
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # المحاولة 1: الأسماء الشائعة
            if self.try_login(soup, username, password, login_url, 'common'):
                return True
                
            # المحاولة 2: البحث التلقائي عن الحقول
            if self.try_login(soup, username, password, login_url, 'auto'):
                return True
                
            return False
            
        except Exception as e:
            self.update_progress(f"خطأ تقني: {str(e)}", 0)
            return False
    
    def try_login(self, soup, username, password, login_url, method):
        """محاولة الدخول بطريقة محددة"""
        try:
            hidden_fields = self.extract_hidden_fields(soup)
            login_data = hidden_fields.copy()
            
            if method == 'common':
                # المحاولة بالأسماء الشائعة
                login_data['ctl00$ContentPlaceHolder1$txtUserName'] = username
                login_data['ctl00$ContentPlaceHolder1$txtPassword'] = password
                login_data['ctl00$ContentPlaceHolder1$btnLogin'] = 'دخول'
                
            elif method == 'auto':
                # البحث التلقائي عن الحقول
                username_field = self.find_username_field(soup)
                password_field = self.find_password_field(soup)
                
                if username_field and password_field:
                    login_data[username_field] = username
                    login_data[password_field] = password
                else:
                    return False
            
            self.update_progress("جاري تسجيل الدخول...", 30)
            
            response = self.session.post(login_url, data=login_data, timeout=30)
            
            if self.check_login_success(response):
                self.is_logged_in = True
                self.update_progress("تم الدخول بنجاح!", 50)
                return True
            else:
                return False
                
        except Exception as e:
            print(f"❌ خطأ في المحاولة {method}: {e}")
            return False
    
    def extract_hidden_fields(self, soup):
        """استخراج الحقول المخفية"""
        hidden_fields = {}
        for inp in soup.find_all('input', type='hidden'):
            name = inp.get('name')
            value = inp.get('value', '')
            if name:
                hidden_fields[name] = value
        return hidden_fields
    
    def find_username_field(self, soup):
        """البحث عن حقل اسم المستخدم"""
        patterns = ['txtUserName', 'UserName', 'username', 'user']
        return self.find_field_by_patterns(soup, patterns)
    
    def find_password_field(self, soup):
        """البحث عن حقل كلمة المرور"""
        patterns = ['txtPassword', 'Password', 'password', 'pass']
        return self.find_field_by_patterns(soup, patterns)
    
    def find_field_by_patterns(self, soup, patterns):
        """البحث عن حقل باستخدام الأنماط"""
        for pattern in patterns:
            field = soup.find('input', {'name': lambda x: x and pattern.lower() in x.lower()})
            if field:
                return field.get('name')
        return None
    
    def check_login_success(self, response):
        """التحقق من نجاح الدخول"""
        success_indicators = ['تسجيل خروج', 'Logout', 'logout', 'لوحة التحكم']
        response_text = response.text
        return any(indicator in response_text for indicator in success_indicators)
    
    def scrape_real_data(self):
        """استخراج البيانات الحقيقية من النظام"""
        try:
            self.update_progress("جاري البحث عن بيانات الطلاب...", 60)
            
            # استخراج بيانات الطلاب
            students_data = self.scrape_students()
            
            self.update_progress("جاري البحث عن بيانات المعلمين...", 80)
            
            # استخراج بيانات المعلمين
            teachers_data = self.scrape_teachers()
            
            self.update_progress("جاري حفظ البيانات...", 90)
            
            # حفظ البيانات في ملف Excel
            filename = self.save_to_excel(students_data, teachers_data)
            
            self.update_progress("اكتمل الاستخراج بنجاح!", 100)
            return filename, students_data, teachers_data
            
        except Exception as e:
            self.update_progress(f"خطأ في الاستخراج: {str(e)}", 0)
            return None, [], []
    
    def scrape_students(self):
        """استخراج بيانات الطلاب من صفحات متعددة"""
        student_urls = [
            "Student/StudentList.aspx",
            "Student/Students.aspx",
            "Reports/StudentList.aspx",
            "Academic/StudentList.aspx",
            "Default.aspx?page=students"
        ]
        
        all_students = []
        
        for url_path in student_urls:
            try:
                print(f"🔍 جاري فحص: {url_path}")
                url = urljoin(self.base_url, url_path)
                response = self.session.get(url, timeout=20)
                
                if response.status_code == 200:
                    students = self.extract_data_from_page(response.content, 'student')
                    if students:
                        print(f"✅ تم العثور على {len(students)} طالب في {url_path}")
                        all_students.extend(students)
                        break  # توقف عند العثور على بيانات
                    else:
                        print(f"⚠️  لم يتم العثور على بيانات طلاب في {url_path}")
                else:
                    print(f"❌ لا يمكن الوصول إلى {url_path}")
                    
            except Exception as e:
                print(f"❌ خطأ في {url_path}: {e}")
                continue
        
        return all_students
    
    def scrape_teachers(self):
        """استخراج بيانات المعلمين من صفحات متعددة"""
        teacher_urls = [
            "Teacher/TeacherList.aspx",
            "Teacher/Teachers.aspx",
            "Reports/TeacherList.aspx",
            "Default.aspx?page=teachers"
        ]
        
        all_teachers = []
        
        for url_path in teacher_urls:
            try:
                print(f"🔍 جاري فحص: {url_path}")
                url = urljoin(self.base_url, url_path)
                response = self.session.get(url, timeout=20)
                
                if response.status_code == 200:
                    teachers = self.extract_data_from_page(response.content, 'teacher')
                    if teachers:
                        print(f"✅ تم العثور على {len(teachers)} معلم في {url_path}")
                        all_teachers.extend(teachers)
                        break  # توقف عند العثور على بيانات
                    else:
                        print(f"⚠️  لم يتم العثور على بيانات معلمين في {url_path}")
                else:
                    print(f"❌ لا يمكن الوصول إلى {url_path}")
                    
            except Exception as e:
                print(f"❌ خطأ في {url_path}: {e}")
                continue
        
        return all_teachers
    
    def extract_data_from_page(self, html_content, data_type):
        """استخراج البيانات من صفحة HTML"""
        soup = BeautifulSoup(html_content, 'html.parser')
        data_list = []
        
        # البحث في جميع الجداول
        tables = soup.find_all('table')
        print(f"📊 وجد {len(tables)} جدول في الصفحة")
        
        for i, table in enumerate(tables):
            rows = table.find_all('tr')
            
            # إذا كان الجدول يحتوي على بيانات (أكثر من صف عنوان)
            if len(rows) > 1:
                print(f"   🔍 فحص الجدول {i+1} ({len(rows)} صف)")
                
                # استخراج العناوين
                headers = []
                if rows[0]:
                    headers = [th.get_text(strip=True) for th in rows[0].find_all(['th', 'td'])]
                    print(f"      العناوين: {headers}")
                
                # معالجة صفوف البيانات
                for row_idx, row in enumerate(rows[1:], 1):
                    cols = row.find_all(['td', 'th'])
                    if len(cols) >= 2:  # إذا كان هناك بيانات كافية
                        item_data = self.parse_table_row(cols, headers, data_type)
                        if item_data and self.is_real_data(item_data):
                            data_list.append(item_data)
                            print(f"      ✅ صف {row_idx}: {item_data.get('name', 'غير معروف')}")
        
        print(f"📈 إجمالي البيانات المستخرجة: {len(data_list)}")
        return data_list
    
    def parse_table_row(self, cols, headers, data_type):
        """تحليل صف من الجدول"""
        try:
            data = {}
            
            for i, col in enumerate(cols):
                text = col.get_text(strip=True)
                if not text or text in ['', '&nbsp;']:
                    continue
                
                # استخدام العناوين إذا كانت متوفرة
                if i < len(headers) and headers[i]:
                    header_text = headers[i].lower()
                    if any(word in header_text for word in ['اسم', 'name']):
                        data['name'] = text
                    elif any(word in header_text for word in ['رقم', 'id', 'كود']):
                        data['id'] = text
                    elif any(word in header_text for word in ['صف', 'مرحلة', 'grade']):
                        data['grade'] = text
                    elif any(word in header_text for word in ['فصل', 'شعبة', 'class']):
                        data['class'] = text
                    elif any(word in header_text for word in ['جنس', 'gender']):
                        data['gender'] = text
                    elif any(word in header_text for word in ['مادة', 'تخصص', 'subject']):
                        data['subject'] = text
                else:
                    # استخدام المواقع الافتراضية
                    if i == 0:
                        data['id'] = text
                    elif i == 1:
                        data['name'] = text
                    elif i == 2 and data_type == 'student':
                        data['grade'] = text
                    elif i == 3 and data_type == 'student':
                        data['class'] = text
                    elif i == 2 and data_type == 'teacher':
                        data['subject'] = text
            
            return data
            
        except Exception as e:
            print(f"⚠️  خطأ في تحليل الصف: {e}")
            return None
    
    def is_real_data(self, data):
        """التحقق من أن البيانات حقيقية وليست عناوين"""
        name = data.get('name', '')
        
        # استبعاد القيم التي تبدو كعناوين
        invalid_patterns = ['اسم', 'name', 'الاسم', 'رقم', 'id', 'كود', 'صف', 'فصل']
        
        if any(pattern in name.lower() for pattern in invalid_patterns):
            return False
        
        # يجب أن يحتوي على اسم حقيقي
        if len(name.strip()) < 2:
            return False
            
        return True
    
    def save_to_excel(self, students_data, teachers_data):
        """حفظ البيانات في ملف Excel"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"البيانات_الحقيقية_شهداء_الكرامة_{timestamp}.xlsx"
        
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            # صفحة الملخص
            summary_data = {
                'نوع البيانات': ['الطلاب', 'المعلمين', 'تاريخ الاستخراج'],
                'العدد': [
                    len(students_data),
                    len(teachers_data),
                    datetime.now().strftime("%Y-%m-%d %H:%M")
                ]
            }
            pd.DataFrame(summary_data).to_excel(writer, sheet_name='ملخص', index=False)
            
            # بيانات الطلاب
            if students_data:
                students_df = pd.DataFrame(students_data)
                students_df.to_excel(writer, sheet_name='الطلاب', index=False)
                
                # تنظيم حسب الصفوف إذا كانت البيانات متوفرة
                if 'grade' in students_df.columns:
                    for grade in students_df['grade'].unique():
                        if grade and str(grade).strip():
                            grade_data = students_df[students_df['grade'] == grade]
                            sheet_name = f"طلاب_{grade}"[:31]
                            grade_data.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # بيانات المعلمين
            if teachers_data:
                teachers_df = pd.DataFrame(teachers_data)
                teachers_df.to_excel(writer, sheet_name='المعلمين', index=False)
        
        print(f"💾 تم حفظ البيانات في: {filename}")
        return filename

# إدارة الجلسات
active_scrapers = {}

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    
    scraper_id = str(time.time())
    scraper = RealDataScraper()
    active_scrapers[scraper_id] = scraper
    
    if scraper.smart_login(username, password):
        session['scraper_id'] = scraper_id
        session['logged_in'] = True
        return jsonify({'success': True, 'message': 'تم الدخول إلى نظام أجلال بنجاح!'})
    else:
        return jsonify({'success': False, 'message': 'فشل في الدخول. تحقق من اسم المستخدم وكلمة المرور.'})

@app.route('/dashboard')
def dashboard():
    if not session.get('logged_in'):
        return redirect('/')
    return render_template('dashboard.html')

@app.route('/start_extraction', methods=['POST'])
def start_extraction():
    if not session.get('logged_in'):
        return jsonify({'success': False, 'message': 'غير مسجل الدخول'})
    
    scraper_id = session['scraper_id']
    scraper = active_scrapers.get(scraper_id)
    
    def run_extraction():
        filename, students_data, teachers_data = scraper.scrape_real_data()
        scraper.result = {
            'filename': filename,
            'students_count': len(students_data),
            'teachers_count': len(teachers_data)
        }
    
    thread = threading.Thread(target=run_extraction)
    thread.start()
    
    return jsonify({'success': True, 'message': 'بدأ استخراج البيانات الحقيقية'})

@app.route('/get_progress')
def get_progress():
    if not session.get('logged_in'):
        return jsonify({'success': False})
    
    scraper_id = session['scraper_id']
    scraper = active_scrapers.get(scraper_id)
    
    if scraper:
        return jsonify({
            'success': True,
            'status': scraper.progress['status'],
            'percentage': scraper.progress['percentage'],
            'has_result': hasattr(scraper, 'result')
        })
    return jsonify({'success': False})

@app.route('/get_result')
def get_result():
    if not session.get('logged_in'):
        return jsonify({'success': False})
    
    scraper_id = session['scraper_id']
    scraper = active_scrapers.get(scraper_id)
    
    if scraper and hasattr(scraper, 'result'):
        return jsonify({
            'success': True,
            'filename': scraper.result['filename'],
            'students_count': scraper.result['students_count'],
            'teachers_count': scraper.result['teachers_count']
        })
    return jsonify({'success': False})

@app.route('/download/<filename>')
def download_file(filename):
    if not session.get('logged_in'):
        return "غير مسجل الدخول"
    return send_file(filename, as_attachment=True)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)