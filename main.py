from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Literal, Optional

app = FastAPI()

rooms = [
    {
        "id": 1,
        "code": "R101",
        "name": "Room 101",
        "capacity": 30,
        "status": "AVAILABLE",
    },
    {
        "id": 2,
        "code": "R102",
        "name": "Room 102",
        "capacity": 20,
        "status": "AVAILABLE",
    },
    {
        "id": 3,
        "code": "R103",
        "name": "Room 103",
        "capacity": 40,
        "status": "MAINTENANCE",
    },
]

room_bookings = [
    {
        "id": 1,
        "room_id": 1,
        "class_name": "Python Basic",
        "student_count": 25,
        "date": "2026-07-01",
        "slot": "MORNING",
    }
]


class CreateRooms(BaseModel):
    code: str = Field(..., min_length=1, description="Mã phòng không được rỗng")
    name: str = Field(..., min_length=1, description="Tên phòng không được rỗng")
    capacity: int = Field(..., gt=0, description="Sức chứa phải lớn hơn 0")
    status: Literal["AVAILABLE", "IN_USE", "MAINTENANCE"]


class UpdateRoom(BaseModel):
    name: str = Field(..., min_length=1)
    capacity: int = Field(..., gt=0)
    status: Literal["AVAILABLE", "IN_USE", "MAINTENANCE"]


class BookRoom(BaseModel):
    room_id: int = Field(..., ge=1)
    class_name: str = Field(..., min_length=1)
    student_count: int = Field(
        ..., gt=0, description="Số lượng học viên phải lớn hơn 0"
    )
    date: str = Field(..., pattern=r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$")
    slot: Literal["MORNING", "AFTERNOON", "EVENING"]


@app.post("/rooms", status_code=201)
def post_rooms(room: CreateRooms):
    if any(r["code"].lower() == room.code.lower() for r in rooms):
        raise HTTPException(status_code=400, detail="Mã phòng (code) đã tồn tại")

    new_id = rooms[-1]["id"] + 1 if rooms else 1

    new_room = {
        "id": new_id,
        "code": room.code,
        "name": room.name,
        "capacity": room.capacity,
        "status": room.status,
    }
    rooms.append(new_room)
    return {"message": "Thêm phòng mới thành công", "data": new_room}


@app.get("/rooms")
def get_rooms(
    keyword: Optional[str] = Query(None, description="Tìm theo code hoặc name"),
    status: Optional[Literal["AVAILABLE", "IN_USE", "MAINTENANCE"]] = None,
    min_capacity: Optional[int] = Query(None, gt=0),
):
    filtered_rooms = rooms.copy()

    if keyword:
        keyword = keyword.lower()
        filtered_rooms = [
            r
            for r in filtered_rooms
            if keyword in r["code"].lower() or keyword in r["name"].lower()
        ]

    if status:
        filtered_rooms = [r for r in filtered_rooms if r["status"] == status]

    if min_capacity:
        filtered_rooms = [r for r in filtered_rooms if r["capacity"] >= min_capacity]

    return {"data": filtered_rooms}


@app.get("/rooms/{room_id}")
def get_room_by_id(room_id: int):
    room = next((r for r in rooms if r["id"] == room_id), None)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    return {"data": room}


@app.put("/rooms/{room_id}")
def put_room(room_id: int, up_room: UpdateRoom):
    room = next((r for r in rooms if r["id"] == room_id), None)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    room["name"] = up_room.name
    room["capacity"] = up_room.capacity
    room["status"] = up_room.status
    return {"message": f"Cập nhật phòng {room_id} thành công", "data": room}


@app.delete("/rooms/{room_id}")
def delete_room(room_id: int):
    room = next((r for r in rooms if r["id"] == room_id), None)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    rooms.remove(room)
    return {"message": f"Đã xóa thành công phòng {room_id}"}


@app.post("/room-bookings", status_code=201)
def post_booking(booking: BookRoom):
    room = next((r for r in rooms if r["id"] == booking.room_id), None)
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    if room["status"] != "AVAILABLE":
        raise HTTPException(
            status_code=400,
            detail="Phòng học hiện không sẵn sàng (đang bảo trì hoặc sử dụng)",
        )

    if booking.student_count > room["capacity"]:
        raise HTTPException(
            status_code=400,
            detail=f"Số học viên ({booking.student_count}) vượt quá sức chứa của phòng ({room['capacity']})",
        )

    is_duplicate = any(
        b["room_id"] == booking.room_id
        and b["date"] == booking.date
        and b["slot"] == booking.slot
        for b in room_bookings
    )
    if is_duplicate:
        raise HTTPException(
            status_code=400,
            detail="Phòng học này đã có người đặt vào ngày và ca học này rồi!",
        )

    new_id = room_bookings[-1]["id"] + 1 if room_bookings else 1
    new_booking = {
        "id": new_id,
        "room_id": booking.room_id,
        "class_name": booking.class_name,
        "student_count": booking.student_count,
        "date": booking.date,
        "slot": booking.slot,
    }
    room_bookings.append(new_booking)
    return {"message": "Đặt phòng thành công", "data": new_booking}


@app.get("/room-bookings")
def get_bookings():
    return {"data": room_bookings}
