"""
Student CRUD API endpoints.
"""

import os
import tempfile
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form

from database import get_store
from schemas import StudentUpdate
import crud


router = APIRouter(prefix="/api/students", tags=["students"])


@router.get("")
def list_students(
    class_: str | None = None,
    section: str | None = None,
    search: str | None = None,
    store=Depends(get_store),
):
    return crud.list_students(store, class_=class_, section=section, search=search)


@router.post("")
async def register_student(
    name: str = Form(...),
    roll_number: str = Form(...),
    class_: str = Form(..., alias="class"),
    section: str | None = Form(None),
    email: str | None = Form(None),
    photos: List[UploadFile] = File(...),
    store=Depends(get_store),
):
    if len(photos) < 5:
        raise HTTPException(
            status_code=400,
            detail="At least 5 photos are required for robust face encoding.",
        )
    if crud.get_student_by_roll(store, roll_number):
        raise HTTPException(status_code=400, detail="Roll number already exists")

    tmp_paths: list[str] = []
    try:
        for photo in photos:
            suffix = os.path.splitext(photo.filename)[1] if photo.filename else ".jpg"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                content = await photo.read()
                tmp.write(content)
                tmp_paths.append(tmp.name)

        fe = crud.get_face_engine()
        avg_encoding = fe.register_student(-1, tmp_paths)
        if avg_encoding is None:
            raise HTTPException(
                status_code=400,
                detail="Could not detect a face in at least 5 photos. Please retake clear photos.",
            )

        student = crud.create_student(
            store,
            name=name,
            roll_number=roll_number,
            class_=class_,
            section=section,
            email=email,
            face_encoding=avg_encoding,
            photo_paths=tmp_paths,
        )
        fe.register_student(student["id"], tmp_paths)
        return student
    finally:
        for p in tmp_paths:
            try:
                os.unlink(p)
            except OSError:
                pass


@router.put("/{student_id}")
def update_student(
    student_id: int,
    data: StudentUpdate,
    store=Depends(get_store),
):
    result = crud.update_student(store, student_id, data.model_dump(exclude_unset=True))
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return result


@router.delete("/{student_id}", status_code=204)
def delete_student(student_id: int, store=Depends(get_store)):
    if not crud.delete_student(store, student_id):
        raise HTTPException(status_code=404, detail="Student not found")
