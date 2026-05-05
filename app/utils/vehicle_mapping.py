from app.models.vehicle import VehicleType

VEHICLE_CATEGORY_MAP = {
    VehicleType.suv: ["Toyota RAV4", "TXL Prado", "V8", "BMW/LC 300"],
    VehicleType.sedan: ["Toyota Corolla", "Toyota Axio"],
    VehicleType.van: ["Highroof Van", "Staria Van"],
    VehicleType.bus: ["Coaster Bus", "Executive Bus", "Presidential Bus"],
}


def resolve_vehicle_model(vehicle_type: VehicleType, model: str) -> str:
    allowed_models = VEHICLE_CATEGORY_MAP.get(vehicle_type, [])

    if model in allowed_models:
        return model

    return allowed_models[0] if allowed_models else model