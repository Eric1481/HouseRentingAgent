"""数据源模块 - 获取租房信息"""
import random
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from config import Config
from models import HouseListing, RoomType, TransportInfo, FacilityInfo, DiscountInfo


class MockDataSource:
    """模拟数据源 - 生成虚拟房源数据用于演示"""

    # 模拟数据配置
    DISTRICTS = ["朝阳区", "海淀区", "丰台区", "东城区", "西城区", "昌平区", "大兴区"]
    LOCATIONS = {
        "朝阳区": ["国贸", "望京", "三里屯", "大望路", "东直门"],
        "海淀区": ["中关村", "五道口", "西二旗", "清河", "上地"],
        "丰台区": ["丽泽", "西局", "丰台科技园", "草桥"],
        "东城区": ["东直门", "安定门", "朝阳门", "建国门"],
        "西城区": ["西直门", "阜成门", "复兴门", "金融街"],
        "昌平区": ["回龙观", "天通苑", "西三旗", "立水桥"],
        "大兴区": ["亦庄", "旧宫", "黄村", "西红门"]
    }
    METRO_LINES = ["1号线", "2号线", "4号线", "5号线", "6号线", "8号线", "10号线", "13号线", "14号线", "15号线"]
    ORIENTATIONS = ["南北通透", "朝南", "朝北", "朝东", "朝西", "东南", "西南"]
    DECORATIONS = ["精装修", "简装修", "豪装", "毛坯"]
    FACILITIES = ["沃尔玛", "家乐福", "物美", "永辉", "三甲医院", "二甲医院", "小学", "中学", "大学", "购物中心", "万达"]

    def __init__(self):
        self._cache = {}

    def search(self, params: Dict[str, Any]) -> List[HouseListing]:
        """
        根据搜索参数返回模拟房源

        Args:
            params: 搜索参数

        Returns:
            List[HouseListing]: 房源列表
        """
        # 根据参数决定生成数量
        count = random.randint(15, 30)

        listings = []
        for _ in range(count):
            listing = self._generate_listing(params)
            listings.append(listing)

        # 如果指定了区域，优先返回该区域房源
        if params.get("districts"):
            prioritized = []
            for listing in listings:
                if listing.district in params["districts"]:
                    prioritized.insert(0, listing)
                else:
                    prioritized.append(listing)
            listings = prioritized

        return listings

    def get_by_id(self, listing_id: str) -> Optional[HouseListing]:
        """根据ID获取房源"""
        return self._cache.get(listing_id)

    def _generate_listing(self, params: Dict[str, Any]) -> HouseListing:
        """生成单个房源数据"""
        # 选择区域
        if params.get("districts"):
            district = random.choice(params["districts"])
        else:
            district = random.choice(self.DISTRICTS)

        # 选择具体位置
        location = random.choice(self.LOCATIONS[district])

        # 生成户型
        room_type = self._generate_room_type(params.get("room_types"))

        # 根据户型生成面积和价格
        area, base_price = self._generate_area_and_price(room_type)

        # 应用价格范围限制
        price_min = params.get("price_min", 0)
        price_max = params.get("price_max", 20000)
        monthly_rent = max(price_min, min(base_price, price_max))

        # 生成优惠信息
        discounts = self._generate_discounts()
        effective_rent = self._calculate_effective_rent(monthly_rent, discounts)

        # 生成交通信息
        transport = self._generate_transport(location)

        # 生成设施信息
        facilities = self._generate_facilities()

        listing_id = str(uuid.uuid4())[:8]

        listing = HouseListing(
            id=listing_id,
            title=f"{district}{location} {self._room_type_to_chinese(room_type)} 精装修",
            description=f"位于{district}{location}的优质房源，交通便利，生活配套齐全。",
            address=f"{district}{location}XX路XX号XX小区",
            district=district,
            area=area,
            room_type=room_type,
            floor=random.randint(1, 28),
            total_floors=random.randint(10, 32),
            orientation=random.choice(self.ORIENTATIONS),
            decoration=random.choice(self.DECORATIONS),
            monthly_rent=monthly_rent,
            deposit_months=random.choice([1, 2]),
            payment_method=random.choice(["押一付一", "押一付三", "押二付三"]),
            discounts=discounts,
            effective_monthly_rent=effective_rent,
            coordinates={"lat": random.uniform(39.8, 40.0), "lng": random.uniform(116.2, 116.5)},
            transport=transport,
            facilities=facilities,
            available_from=(datetime.now() + timedelta(days=random.randint(0, 30))).strftime("%Y-%m-%d"),
            contact_phone=f"138{random.randint(10000000, 99999999)}",
            images=[f"https://example.com/image_{i}.jpg" for i in range(random.randint(3, 8))]
        )

        self._cache[listing_id] = listing
        return listing

    def _generate_room_type(self, preferred_types: Optional[List[str]]) -> RoomType:
        """生成户型"""
        if preferred_types:
            return RoomType(random.choice(preferred_types))
        weights = [0.15, 0.35, 0.30, 0.15, 0.05]
        return random.choices(list(RoomType), weights=weights)[0]

    def _generate_area_and_price(self, room_type: RoomType) -> tuple:
        """根据户型生成面积和价格范围"""
        configs = {
            RoomType.STUDIO: ("area", 25, 45, "price", 2000, 4000),
            RoomType.ONE_BEDROOM: ("area", 40, 65, "price", 3500, 6000),
            RoomType.TWO_BEDROOM: ("area", 60, 90, "price", 5000, 9000),
            RoomType.THREE_BEDROOM: ("area", 85, 130, "price", 7000, 15000),
            RoomType.FOUR_BEDROOM: ("area", 120, 200, "price", 12000, 30000),
        }
        config = configs[room_type]
        area = random.uniform(config[1], config[2])
        price = random.uniform(config[4], config[5])
        return round(area, 1), round(price, 0)

    def _generate_discounts(self) -> List[DiscountInfo]:
        """生成优惠信息"""
        discount_types = [
            ("首月减免", "首月租金减半", None),
            ("免押金", "免押金入住", None),
            ("年付优惠", "年付享9折", 0.9),
            ("新客优惠", "新用户立减500元", 500),
            ("无中介费", "房东直租，无中介费", None),
        ]

        # 随机选择0-2个优惠
        selected = random.sample(discount_types, random.randint(0, 2))
        return [
            DiscountInfo(type=d[0], description=d[1], value=d[2])
            for d in selected
        ]

    def _calculate_effective_rent(self, base_rent: float, discounts: List[DiscountInfo]) -> float:
        """计算优惠后实际月租"""
        effective = base_rent
        for discount in discounts:
            if discount.value and discount.value < 1:  # 折扣
                effective *= discount.value
            elif discount.value and discount.value >= 1:  # 固定减免
                effective -= discount.value / 12  # 分摊到每月
        return round(max(effective, base_rent * 0.8), 0)

    def _generate_transport(self, location: str) -> TransportInfo:
        """生成交通信息"""
        has_metro = random.random() > 0.1  # 90%有地铁

        if has_metro:
            return TransportInfo(
                nearest_metro=f"{location}站",
                metro_distance=random.uniform(200, 1500),
                metro_lines=random.sample(self.METRO_LINES, random.randint(1, 3)),
                bus_routes=[f"{random.randint(1, 999)}路" for _ in range(random.randint(2, 5))],
                transport_score=round(random.uniform(6.5, 9.8), 1)
            )
        else:
            return TransportInfo(
                nearest_metro=None,
                metro_distance=None,
                metro_lines=[],
                bus_routes=[f"{random.randint(1, 999)}路" for _ in range(random.randint(2, 5))],
                transport_score=round(random.uniform(4.0, 6.0), 1)
            )

    def _generate_facilities(self) -> FacilityInfo:
        """生成周边设施信息"""
        return FacilityInfo(
            supermarkets=random.sample(self.FACILITIES[:4], random.randint(1, 3)),
            restaurants=["肯德基", "麦当劳", "海底捞", "必胜客"][:random.randint(0, 4)],
            hospitals=random.sample(self.FACILITIES[4:6], random.randint(0, 2)),
            schools=random.sample(self.FACILITIES[6:9], random.randint(0, 2)),
            malls=random.sample(self.FACILITIES[9:], random.randint(0, 2)),
            facility_score=round(random.uniform(5.5, 9.5), 1)
        )

    @staticmethod
    def _room_type_to_chinese(room_type: RoomType) -> str:
        """户型转中文"""
        mapping = {
            RoomType.STUDIO: "开间",
            RoomType.ONE_BEDROOM: "一室一厅",
            RoomType.TWO_BEDROOM: "两室一厅",
            RoomType.THREE_BEDROOM: "三室一厅",
            RoomType.FOUR_BEDROOM: "四室及以上"
        }
        return mapping[room_type]


class APIDataSource:
    """真实API数据源 - 可接入实际租房平台API"""

    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url
        self.api_key = api_key

    def search(self, params: Dict[str, Any]) -> List[HouseListing]:
        """从真实API获取数据"""
        # TODO: 实现真实API调用
        # 目前回退到模拟数据
        raise NotImplementedError("真实API数据源尚未实现")


def get_data_source():
    """获取配置的数据源"""
    if Config.DATA_SOURCE_TYPE == "mock":
        return MockDataSource()
    elif Config.DATA_SOURCE_TYPE == "api":
        return APIDataSource(Config.DATA_SOURCE_BASE_URL, Config.DATA_SOURCE_API_KEY)
    else:
        raise ValueError(f"Unknown data source type: {Config.DATA_SOURCE_TYPE}")
