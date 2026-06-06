"""种子脚本: 初始化自定义宣教材料数据"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from dotenv import load_dotenv
load_dotenv()

from app.database.base import SessionLocal, Base, engine
from app.models.custom_edu import CustomEduMaterial

# 建表
Base.metadata.create_all(bind=engine)
print("[OK] custom_edu_materials table ensured")

db = SessionLocal()

# 清空旧数据
db.query(CustomEduMaterial).delete()
db.commit()

materials = [
    {"title": "糖尿病患者饮食指导手册", "category": "糖尿病", "description": "详细介绍糖尿病患者日常饮食的注意事项和推荐食谱。", "file_name": "糖尿病饮食指导.pdf", "file_type": "PDF", "file_size": "2.4 MB", "status": "已发布", "uploader": "张医生", "uploader_id": 1},
    {"title": "高血压家庭自测血压方法", "category": "高血压", "description": "图文并茂讲解家庭血压计的使用方法和注意事项。", "file_name": "家庭自测血压.docx", "file_type": "Word", "file_size": "1.8 MB", "status": "已发布", "uploader": "李护士", "uploader_id": 1},
    {"title": "慢阻肺呼吸操教学视频", "category": "慢阻肺", "description": "专业康复师示范慢阻肺患者日常呼吸训练操。", "file_name": "呼吸操教学.mp4", "file_type": "视频", "file_size": "45.6 MB", "status": "审核中", "uploader": "王康复师", "uploader_id": 1},
    {"title": "胰岛素注射部位轮换图", "category": "糖尿病", "description": "清晰标注胰岛素注射的推荐部位和轮换方法。", "file_name": "注射部位图.jpg", "file_type": "图片", "file_size": "856 KB", "status": "已发布", "uploader": "张医生", "uploader_id": 1},
    {"title": "冠心病患者运动康复指南", "category": "冠心病", "description": "介绍冠心病患者安全运动的方式、强度和注意事项。", "file_name": "运动康复指南.pdf", "file_type": "PDF", "file_size": "3.2 MB", "status": "已发布", "uploader": "赵医生", "uploader_id": 1},
    {"title": "降压药物服用注意事项", "category": "高血压", "description": "常见降压药物的服用时间、注意事项和常见副作用。", "file_name": "降压药注意事项.docx", "file_type": "Word", "file_size": "1.2 MB", "status": "已发布", "uploader": "钱药师", "uploader_id": 1},
    {"title": "糖尿病足部护理音频课程", "category": "糖尿病", "description": "音频形式的足部护理讲解，方便老年患者收听。", "file_name": "足部护理课程.mp3", "file_type": "音频", "file_size": "12.3 MB", "status": "审核中", "uploader": "王康复师", "uploader_id": 1},
    {"title": "心肌梗死急救流程图", "category": "冠心病", "description": "心肌梗死发作时的急救流程，适合家属学习。", "file_name": "急救流程图.png", "file_type": "图片", "file_size": "1.1 MB", "status": "已发布", "uploader": "赵医生", "uploader_id": 1},
    {"title": "慢性病患者心理调适指南", "category": "其他", "description": "帮助慢性病患者调整心态，积极面对长期治疗。", "file_name": "心理调适指南.pdf", "file_type": "PDF", "file_size": "2.8 MB", "status": "已驳回", "uploader": "孙心理师", "uploader_id": 1},
    {"title": "痛风患者低嘌呤食谱", "category": "其他", "description": "提供一周低嘌呤饮食的详细食谱和烹饪方法。", "file_name": "低嘌呤食谱.docx", "file_type": "Word", "file_size": "980 KB", "status": "审核中", "uploader": "李护士", "uploader_id": 1},
]

for m in materials:
    db.add(CustomEduMaterial(**m))

db.commit()
print(f"[OK] seeded {len(materials)} custom edu materials")
db.close()
