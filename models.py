"""数据模型定义"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


class RoomType(str, Enum):
    """户型类型"""
    STUDIO = "studio"  # 单间
    ONE_BEDROOM = "1bedroom"  # 一室一厅
    TWO_BEDROOM = "2bedroom"  # 两室一厅
    THREE_BEDROOM = "3bedroom"  # 三室一厅
    FOUR_BEDROOM = "4bedroom"  # 四室及以上


class TransportInfo(BaseModel):
    """交通信息"""
    nearest_metro: Optional[str] = Field(None, description="最近地铁站")
    metro_distance: Optional[float] = Field(None, description="距地铁站距离(米)")
    metro_lines: List[str] = Field(default_factory=list, description="地铁线路")
    bus_routes: List[str] = Field(default_factory=list, description="公交路线")
    transport_score: float = Field(0.0, ge=0, le=10, description="交通便利度评分")


class FacilityInfo(BaseModel):
    """周边设施"""
    supermarkets: List[str] = Field(default_factory=list, description="附近超市")
    restaurants: List[str] = Field(default_factory=list, description="附近餐厅")
    hospitals: List[str] = Field(default_factory=list, description="附近医院")
    schools: List[str] = Field(default_factory=list, description="附近学校")
    malls: List[str] = Field(default_factory=list, description="附近商场")
    facility_score: float = Field(0.0, ge=0, le=10, description="生活便利度评分")


class DiscountInfo(BaseModel):
    """优惠信息"""
    type: str = Field(..., description="优惠类型")
    description: str = Field(..., description="优惠描述")
    value: Optional[float] = Field(None, description="优惠金额或折扣")


class HouseListing(BaseModel):
    """房源信息"""
    id: str = Field(..., description="房源ID")
    title: str = Field(..., description="房源标题")
    description: str = Field(..., description="房源描述")

    # 基本信息
    address: str = Field(..., description="详细地址")
    district: str = Field(..., description="行政区")
    area: float = Field(..., description="面积(平方米)")
    room_type: RoomType = Field(..., description="户型")
    floor: int = Field(..., description="楼层")
    total_floors: int = Field(..., description="总楼层")
    orientation: str = Field(..., description="朝向")
    decoration: str = Field(..., description="装修情况")

    # 价格信息
    monthly_rent: float = Field(..., description="月租金")
    deposit_months: int = Field(1, description="押金月数")
    payment_method: str = Field("押一付三", description="付款方式")

    # 优惠信息
    discounts: List[DiscountInfo] = Field(default_factory=list, description="优惠活动")
    effective_monthly_rent: float = Field(..., description="考虑优惠后的实际月租")

    # 位置与设施
    coordinates: Optional[Dict[str, float]] = Field(None, description="经纬度")
    transport: TransportInfo = Field(default_factory=TransportInfo)
    facilities: FacilityInfo = Field(default_factory=FacilityInfo)

    # 房源状态
    available_from: str = Field(..., description="可入住时间")
    contact_phone: Optional[str] = Field(None, description="联系电话")
    images: List[str] = Field(default_factory=list, description="房源图片")

    # 评分（由决策引擎计算）
    match_score: float = Field(0.0, description="综合匹配度评分")
    reason: str = Field("", description="推荐理由")


class UserRequirements(BaseModel):
    """用户需求"""
    # 预算
    budget_min: Optional[float] = Field(None, description="最低预算")
    budget_max: Optional[float] = Field(None, description="最高预算")

    # 位置偏好
    preferred_districts: List[str] = Field(default_factory=list, description="偏好区域")
    preferred_locations: List[str] = Field(default_factory=list, description="偏好地点")
    max_distance_to_metro: Optional[float] = Field(None, description="距地铁最大距离")

    # 户型
    preferred_room_types: List[RoomType] = Field(default_factory=list, description="偏好户型")
    min_area: Optional[float] = Field(None, description="最小面积")
    max_area: Optional[float] = Field(None, description="最大面积")

    # 其他偏好
    move_in_date: Optional[str] = Field(None, description="期望入住时间")
    must_have_facilities: List[str] = Field(default_factory=list, description="必需设施")
    special_requirements: List[str] = Field(default_factory=list, description="特殊要求")

    # 原始需求描述
    raw_query: str = Field("", description="用户原始查询")


class RecommendationResult(BaseModel):
    """推荐结果"""
    query: str = Field(..., description="用户查询")
    parsed_requirements: UserRequirements = Field(..., description="解析后的需求")
    total_found: int = Field(..., description="找到房源数")
    recommendations: List[HouseListing] = Field(..., description="推荐房源列表")
    analysis_summary: str = Field(..., description="分析总结")
    next_steps: List[str] = Field(default_factory=list, description="下一步建议")
