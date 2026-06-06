"""Agent 工具、工具组、技能管理接口"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import json

from ..database.base import get_db
from ..models.agent_tool import AgentToolGroup, AgentTool, AgentSkill, agent_skill_tools
from ..core.deps import require_role

router = APIRouter(prefix="/api/agent-tool", tags=["Agent工具管理"])


# ── Schemas ──

class GroupCreate(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    is_universal: bool = False
    sort_order: int = 0
    status: int = 1


class GroupUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    is_universal: Optional[bool] = None
    sort_order: Optional[int] = None
    status: Optional[int] = None


class ToolUpdate(BaseModel):
    display_name: Optional[str] = None
    description: Optional[str] = None
    group_id: Optional[int] = None
    sort_order: Optional[int] = None
    status: Optional[int] = None


class ToolStatusUpdate(BaseModel):
    status: int


class SkillCreate(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    system_prompt: Optional[str] = None
    guidance_text: Optional[str] = None
    group_codes: Optional[List[str]] = None
    is_universal: bool = False
    sort_order: int = 0
    status: int = 1


class SkillUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    icon: Optional[str] = None
    system_prompt: Optional[str] = None
    guidance_text: Optional[str] = None
    group_codes: Optional[List[str]] = None
    is_universal: Optional[bool] = None
    sort_order: Optional[int] = None
    status: Optional[int] = None


class SkillToolsUpdate(BaseModel):
    tool_ids: List[int]


# ── 工具组接口 ──

@router.get("/groups")
def list_groups(
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """列出所有工具组（含每组工具数）"""
    groups = db.query(AgentToolGroup).order_by(AgentToolGroup.sort_order, AgentToolGroup.id).all()
    result = []
    for g in groups:
        tool_count = db.query(AgentTool).filter(AgentTool.group_id == g.id).count()
        result.append({
            "id": g.id,
            "code": g.code,
            "name": g.name,
            "description": g.description,
            "icon": g.icon,
            "is_universal": g.is_universal,
            "sort_order": g.sort_order,
            "status": g.status,
            "tool_count": tool_count,
            "created_at": g.created_at.isoformat() if g.created_at else None,
            "updated_at": g.updated_at.isoformat() if g.updated_at else None,
        })
    return result


@router.post("/groups")
def create_group(
    req: GroupCreate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """新增工具组"""
    if db.query(AgentToolGroup).filter(AgentToolGroup.code == req.code).first():
        raise HTTPException(status_code=400, detail="分组编码已存在")
    group = AgentToolGroup(
        code=req.code,
        name=req.name,
        description=req.description,
        icon=req.icon,
        is_universal=req.is_universal,
        sort_order=req.sort_order,
        status=req.status,
    )
    db.add(group)
    db.commit()
    db.refresh(group)
    return {"id": group.id, "message": "创建成功"}


@router.put("/groups/{group_id}")
def update_group(
    group_id: int,
    req: GroupUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """更新工具组"""
    group = db.query(AgentToolGroup).filter(AgentToolGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="工具组不存在")
    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(group, field, value)
    db.commit()
    return {"message": "更新成功"}


@router.delete("/groups/{group_id}")
def delete_group(
    group_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """删除工具组（工具的 group_id 置 NULL）"""
    group = db.query(AgentToolGroup).filter(AgentToolGroup.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="工具组不存在")
    # 将该组下的工具 group_id 置空
    db.query(AgentTool).filter(AgentTool.group_id == group_id).update({"group_id": None})
    db.delete(group)
    db.commit()
    return {"message": "删除成功"}


# ── 工具接口 ──

@router.get("/tools")
def list_tools(
    group_id: Optional[int] = Query(None, description="按组筛选"),
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """列出工具（可按组筛选）"""
    q = db.query(AgentTool)
    if group_id is not None:
        q = q.filter(AgentTool.group_id == group_id)
    tools = q.order_by(AgentTool.sort_order, AgentTool.id).all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "display_name": t.display_name,
            "description": t.description,
            "parameters": t.parameters,
            "group_id": t.group_id,
            "group_name": t.group.name if t.group else None,
            "group_code": t.group.code if t.group else None,
            "sort_order": t.sort_order,
            "status": t.status,
            "created_at": t.created_at.isoformat() if t.created_at else None,
            "updated_at": t.updated_at.isoformat() if t.updated_at else None,
        }
        for t in tools
    ]


@router.put("/tools/{tool_id}")
def update_tool(
    tool_id: int,
    req: ToolUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """更新工具元数据"""
    tool = db.query(AgentTool).filter(AgentTool.id == tool_id).first()
    if not tool:
        raise HTTPException(status_code=404, detail="工具不存在")
    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(tool, field, value)
    db.commit()
    return {"message": "更新成功"}


@router.put("/tools/{tool_id}/status")
def toggle_tool_status(
    tool_id: int,
    req: ToolStatusUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """切换工具启用/禁用"""
    tool = db.query(AgentTool).filter(AgentTool.id == tool_id).first()
    if not tool:
        raise HTTPException(status_code=404, detail="工具不存在")
    tool.status = req.status
    db.commit()
    return {"message": "状态更新成功"}


# ── 技能接口 ──

@router.get("/skills")
def list_skills(
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """列出所有技能（含关联工具数）"""
    skills = db.query(AgentSkill).order_by(AgentSkill.sort_order, AgentSkill.id).all()
    return [
        {
            "id": s.id,
            "code": s.code,
            "name": s.name,
            "description": s.description,
            "icon": s.icon,
            "system_prompt": s.system_prompt,
            "guidance_text": s.guidance_text,
            "group_codes": s.group_codes or [],
            "is_universal": s.is_universal,
            "sort_order": s.sort_order,
            "status": s.status,
            "tool_count": len(s.tools),
            "created_at": s.created_at.isoformat() if s.created_at else None,
            "updated_at": s.updated_at.isoformat() if s.updated_at else None,
        }
        for s in skills
    ]


@router.post("/skills")
def create_skill(
    req: SkillCreate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """新增技能"""
    if db.query(AgentSkill).filter(AgentSkill.code == req.code).first():
        raise HTTPException(status_code=400, detail="技能编码已存在")
    skill = AgentSkill(
        code=req.code,
        name=req.name,
        description=req.description,
        icon=req.icon,
        system_prompt=req.system_prompt,
        guidance_text=req.guidance_text,
        group_codes=req.group_codes,
        is_universal=req.is_universal,
        sort_order=req.sort_order,
        status=req.status,
    )
    db.add(skill)
    db.commit()
    db.refresh(skill)
    return {"id": skill.id, "message": "创建成功"}


@router.get("/skills/{skill_id}")
def get_skill(
    skill_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """获取技能详情（含关联工具列表）"""
    skill = db.query(AgentSkill).filter(AgentSkill.id == skill_id).first()
    if not skill:
        raise HTTPException(status_code=404, detail="技能不存在")
    return {
        "id": skill.id,
        "code": skill.code,
        "name": skill.name,
        "description": skill.description,
        "icon": skill.icon,
        "system_prompt": skill.system_prompt,
        "guidance_text": skill.guidance_text,
        "group_codes": skill.group_codes or [],
        "is_universal": skill.is_universal,
        "sort_order": skill.sort_order,
        "status": skill.status,
        "tool_count": len(skill.tools),
        "tools": [
            {"id": t.id, "name": t.name, "display_name": t.display_name, "status": t.status}
            for t in skill.tools
        ],
        "created_at": skill.created_at.isoformat() if skill.created_at else None,
        "updated_at": skill.updated_at.isoformat() if skill.updated_at else None,
    }


@router.put("/skills/{skill_id}")
def update_skill(
    skill_id: int,
    req: SkillUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """更新技能（含提示词）"""
    skill = db.query(AgentSkill).filter(AgentSkill.id == skill_id).first()
    if not skill:
        raise HTTPException(status_code=404, detail="技能不存在")
    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(skill, field, value)
    db.commit()
    return {"message": "更新成功"}


@router.delete("/skills/{skill_id}")
def delete_skill(
    skill_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """删除技能"""
    skill = db.query(AgentSkill).filter(AgentSkill.id == skill_id).first()
    if not skill:
        raise HTTPException(status_code=404, detail="技能不存在")
    db.delete(skill)
    db.commit()
    return {"message": "删除成功"}


@router.get("/skills/{skill_id}/tools")
def get_skill_tools(
    skill_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """获取技能下工具列表"""
    skill = db.query(AgentSkill).filter(AgentSkill.id == skill_id).first()
    if not skill:
        raise HTTPException(status_code=404, detail="技能不存在")
    return [
        {"id": t.id, "name": t.name, "display_name": t.display_name, "status": t.status}
        for t in skill.tools
    ]


@router.put("/skills/{skill_id}/tools")
def update_skill_tools(
    skill_id: int,
    req: SkillToolsUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """更新技能关联工具（全量替换）"""
    skill = db.query(AgentSkill).filter(AgentSkill.id == skill_id).first()
    if not skill:
        raise HTTPException(status_code=404, detail="技能不存在")
    # 查询目标工具
    tools = db.query(AgentTool).filter(AgentTool.id.in_(req.tool_ids)).all()
    skill.tools = tools
    db.commit()
    return {"message": "工具关联更新成功", "tool_count": len(tools)}


# ── 同步接口 ──

@router.post("/sync")
def sync_tools(
    db: Session = Depends(get_db),
    _=Depends(require_role("admin")),
):
    """从代码同步工具和分组到数据库"""
    from ..agent.tool_groups import TOOL_GROUPS, UNIVERSAL_TOOLS
    from ..agent.tools import get_agent_tools

    # 分组元数据
    GROUP_META = {
        "health_data":        {"name": "健康数据",   "icon": "DataLine",    "sort_order": 1},
        "medication":         {"name": "用药管理",   "icon": "FirstAidKit", "sort_order": 2},
        "lifestyle":          {"name": "生活方式",   "icon": "Food",        "sort_order": 3},
        "profile_followup":   {"name": "档案随访",   "icon": "User",        "sort_order": 4},
        "alert_intervention": {"name": "预警干预",   "icon": "Bell",        "sort_order": 5},
        "system":             {"name": "系统管理",   "icon": "Setting",     "sort_order": 6},
        "universal":          {"name": "通用工具",   "icon": "Tools",       "sort_order": 0, "is_universal": True},
        "exam_followup":      {"name": "体检随访",   "icon": "Calendar",    "sort_order": 7},
    }

    # 同步分组
    synced_groups = 0
    group_map = {}  # code -> AgentToolGroup
    for code, meta in GROUP_META.items():
        group = db.query(AgentToolGroup).filter(AgentToolGroup.code == code).first()
        if not group:
            group = AgentToolGroup(
                code=code,
                name=meta["name"],
                icon=meta.get("icon"),
                sort_order=meta.get("sort_order", 0),
                is_universal=meta.get("is_universal", False),
            )
            db.add(group)
            db.flush()
            synced_groups += 1
        group_map[code] = group

    # 构建工具名 -> 组code 映射
    tool_to_group = {}
    for group_code, tool_names in TOOL_GROUPS.items():
        for name in tool_names:
            tool_to_group[name] = group_code
    for name in UNIVERSAL_TOOLS:
        tool_to_group[name] = "universal"

    # 获取全量工具以提取 docstring
    all_tools = get_agent_tools(db, 0)
    tool_docs = {}
    for t in all_tools:
        tool_docs[t.name] = t.description or ""

    # 同步工具
    synced_tools = 0
    for tool_name, group_code in tool_to_group.items():
        tool = db.query(AgentTool).filter(AgentTool.name == tool_name).first()
        group = group_map.get(group_code)
        if not tool:
            tool = AgentTool(
                name=tool_name,
                display_name=tool_name,
                description=tool_docs.get(tool_name, ""),
                group_id=group.id if group else None,
            )
            db.add(tool)
            synced_tools += 1
        else:
            # 更新描述和分组
            tool.description = tool_docs.get(tool_name, tool.description)
            if group:
                tool.group_id = group.id

    db.commit()

    # ── 同步默认技能 ──
    SKILL_DEFAULTS = [
        {
            "code": "skill_health_data",
            "name": "健康数据管理",
            "icon": "DataLine",
            "group_codes": ["health_data"],
            "sort_order": 1,
            "system_prompt": (
                "你正在使用【健康数据管理】技能。请注意以下指导：\n"
                "- 空腹血糖正常范围：4.4-7.0 mmol/L；餐后2h血糖 <10.0 mmol/L\n"
                "- 血压正常范围：收缩压 90-140 mmHg，舒张压 60-90 mmHg\n"
                "- 当数据异常时应提醒患者及时就医或联系主管医生\n"
                "- 记录数据时要确认测量时间和测量条件"
            ),
        },
        {
            "code": "skill_medication",
            "name": "用药管理",
            "icon": "FirstAidKit",
            "group_codes": ["medication"],
            "sort_order": 2,
            "system_prompt": (
                "你正在使用【用药管理】技能。请注意以下指导：\n"
                "- 任何用药调整建议都必须声明'请咨询主管医生后再调整用药方案'\n"
                "- 关注用药依从性，对漏服情况给予温和提醒\n"
                "- 注意药物相互作用和禁忌症提示"
            ),
        },
        {
            "code": "skill_lifestyle",
            "name": "生活方式管理",
            "icon": "Food",
            "group_codes": ["lifestyle"],
            "sort_order": 3,
            "system_prompt": (
                "你正在使用【生活方式管理】技能。请注意以下指导：\n"
                "- 糖尿病患者每日总热量建议 25-30 kcal/kg 标准体重\n"
                "- 建议每周至少 150 分钟中等强度有氧运动\n"
                "- 饮食记录应关注碳水化合物摄入量和升糖指数"
            ),
        },
        {
            "code": "skill_profile_followup",
            "name": "档案随访",
            "icon": "User",
            "group_codes": ["profile_followup"],
            "sort_order": 4,
            "system_prompt": "",
        },
        {
            "code": "skill_alert_intervention",
            "name": "预警干预",
            "icon": "Bell",
            "group_codes": ["alert_intervention"],
            "sort_order": 5,
            "system_prompt": (
                "你正在使用【预警干预】技能。请注意以下指导：\n"
                "- 危急值（血糖<3.9或>16.7 mmol/L、血压>180/120 mmHg）需立即提醒就医\n"
                "- 干预方案应分级处理：一般预警→加强监测，严重预警→联系医生"
            ),
        },
        {
            "code": "skill_exam_followup",
            "name": "体检随访",
            "icon": "Calendar",
            "group_codes": ["exam_followup"],
            "sort_order": 6,
            "system_prompt": "",
        },
        {
            "code": "skill_system",
            "name": "系统管理",
            "icon": "Setting",
            "group_codes": ["system"],
            "sort_order": 7,
            "system_prompt": "",
        },
        {
            "code": "skill_universal",
            "name": "通用技能",
            "icon": "Tools",
            "group_codes": ["universal"],
            "sort_order": 0,
            "is_universal": True,
            "system_prompt": "",
        },
    ]

    synced_skills = 0
    for sd in SKILL_DEFAULTS:
        skill = db.query(AgentSkill).filter(AgentSkill.code == sd["code"]).first()
        if not skill:
            skill = AgentSkill(
                code=sd["code"],
                name=sd["name"],
                icon=sd.get("icon"),
                group_codes=sd.get("group_codes", []),
                is_universal=sd.get("is_universal", False),
                sort_order=sd.get("sort_order", 0),
                system_prompt=sd.get("system_prompt", ""),
            )
            db.add(skill)
            db.flush()
            synced_skills += 1

            # 根据 group_codes 关联对应组下的工具
            for gc in sd.get("group_codes", []):
                group_obj = group_map.get(gc)
                if group_obj:
                    group_tools = db.query(AgentTool).filter(AgentTool.group_id == group_obj.id).all()
                    for gt in group_tools:
                        if gt not in skill.tools:
                            skill.tools.append(gt)

    db.commit()
    return {
        "message": "同步完成",
        "synced_groups": synced_groups,
        "synced_tools": synced_tools,
        "synced_skills": synced_skills,
        "total_groups": len(GROUP_META),
        "total_tools": len(tool_to_group),
        "total_skills": len(SKILL_DEFAULTS),
    }
