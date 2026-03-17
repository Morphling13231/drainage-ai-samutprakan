import streamlit as st
import pandas as pd
import math
import numpy as np

# 1. ตั้งค่าหน้าเว็บ
st.set_page_config(page_title="Drainage AI - Samut Prakan", layout="wide")
st.title("🌊 ระบบ AI ออกแบบท่อระบายน้ำ (จ.สมุทรปราการ TR 5 ปี)")
st.markdown("กรอกข้อมูลพื้นที่ (A) และความยาวท่อ (L) ลงในตาราง โปรแกรมจะคำนวณและส่งต่อเวลา $t_c$ ให้ท่อถัดไปอัตโนมัติ")

# 2. ตั้งค่าเริ่มต้นสำหรับตารางกรอกข้อมูล
if "input_data" not in st.session_state:
    st.session_state.input_data = pd.DataFrame({
        "Pipe Name": ["A1", "A2", "A3"],
        "Area (sq.km)": [0.05, 0.04, 0.06],
        "Length (m)": [200.0, 150.0, 300.0],
        "C": [0.8, 0.8, 0.8],
        "S": [0.001, 0.001, 0.001],
        "n": [0.015, 0.015, 0.015]
    })

# แถบด้านข้างสำหรับตั้งค่าเวลาเริ่มต้น
with st.sidebar:
    st.header("⚙️ ตั้งค่าเริ่มต้น")
    start_tc = st.number_input("เวลา Time of Concentration เริ่มต้น (นาที)", min_value=1.0, value=10.0, step=1.0)
    st.markdown("---")
    st.markdown("**สมการความเข้มฝน (สมุทรปราการ 5 ปี):**")
    st.latex(r"I = \frac{2363.09}{(t_d + 10.78)^{0.8512}}")

# 3. ตารางรับข้อมูลจากผู้ใช้
st.subheader("📝 1. ตารางกรอกข้อมูล (สามารถแก้ไขและกดเพิ่มแถวได้ด้านล่างตาราง)")
edited_df = st.data_editor(st.session_state.input_data, num_rows="dynamic", use_container_width=True)

# 4. ปุ่มรัน AI
if st.button("🚀 รันการคำนวณออกแบบ (Run AI)", type="primary"):
    results = []
    current_tc = start_tc 
    
    # ค่าคงที่ Keifer & Chu สมุทรปราการ TR 5 ปี
    a, b, c_val = 2363.0869, 10.7796, 0.8512
    # ขนาดท่อมาตรฐานที่มีขาย (เมตร)
    commercial_sizes = np.array([0.3, 0.4, 0.6, 0.8, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0])

    # เริ่มลูปคำนวณทีละแถว
    for index, row in edited_df.iterrows():
        name = row["Pipe Name"]
        A = row["Area (sq.km)"]
        L = row["Length (m)"]
        C = row["C"]
        S = row["S"]
        n = row["n"]
        
        try:
            # 4.1 หาความเข้มฝน I และปริมาณน้ำ Qp
            I = a / ((current_tc + b)**c_val)
            Qp = (C * I * A) / 3.6
            
            # 4.2 เลือกขนาดท่อ (Manning's Equation)
            D_min = ((Qp * n) / (0.3117 * math.sqrt(S))) ** (3/8)
            valid_sizes = commercial_sizes[commercial_sizes >= D_min]
            
            if len(valid_sizes) > 0:
                chosen_D = valid_sizes[0]
                
                # 4.3 หาความเร็ว V และเช็คเกณฑ์
                R = chosen_D / 4
                V = (1/n) * (R**(2/3)) * math.sqrt(S)
                status = "✅ Pass" if 0.6 <= V <= 3.0 else "⚠️ Check V"
                
                # 4.4 เก็บผลลัพธ์
                results.append({
                    "Pipe Name": name,
                    "tc (min)": round(current_tc, 2),
                    "I (mm/hr)": round(I, 2),
                    "Qp (m³/s)": round(Qp, 4),
                    "Min D (m)": round(D_min, 4),
                    "Chosen D (m)": chosen_D,
                    "Velocity (m/s)": round(V, 2),
                    "Status": status
                })
                
                # 4.5 Routing: เอาความเร็ว V ไปหาเวลาไหลในท่อ เพื่อบวกเป็น tc ให้ท่อถัดไป
                time_of_flow = L / (60 * V) # แปลงวินาทีเป็นนาที
                current_tc = current_tc + time_of_flow
                
            else:
                st.error(f"❌ ท่อ {name} มีปริมาณน้ำ (Qp = {Qp:.2f}) มากเกินกว่าขนาดท่อมาตรฐานที่มี")
                break
                
        except Exception as e:
            st.error(f"เกิดข้อผิดพลาดในการคำนวณแถวที่ {name}: {e}")
            break

    # 5. แสดงผลลัพธ์เมื่อคำนวณสำเร็จ
    if len(results) == len(edited_df):
        st.success("🎉 AI คำนวณเสร็จสิ้นเรียบร้อยแล้ว!")
        result_df = pd.DataFrame(results)
        
        st.subheader("📊 2. ตารางผลลัพธ์การออกแบบ")
        st.dataframe(result_df, use_container_width=True)
        
        # 6. สร้างปุ่มให้ดาวน์โหลดผลลัพธ์
        csv = result_df.to_csv(index=False).encode('utf-8-sig') # ใช้ utf-8-sig เพื่อให้อ่านภาษาไทยใน Excel ได้
        st.download_button(
            label="💾 ดาวน์โหลดผลลัพธ์ (CSV)",
            data=csv,
            file_name='drainage_design_results.csv',
            mime='text/csv',
        )