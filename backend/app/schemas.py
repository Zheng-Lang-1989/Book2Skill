from __future__ import annotations

from pydantic import BaseModel, Field


class ApiResponse(BaseModel):
    code: int
    message: str
    data: dict | list | str | None = None


class UploadFileInfo(BaseModel):
    file_id: str
    file_name: str
    file_size: int
    file_format: str
    upload_time: str


class ParseRequest(BaseModel):
    file_id: str
    user_id: str | None = None


class ParseResponseData(BaseModel):
    file_id: str
    progress: int
    parse_file_path: str | None = None
    status: str
    error_msg: str | None = None


class ConvertRequest(BaseModel):
    parse_file_path: str
    file_id: str
    user_id: str | None = None
    custom_params: dict = Field(default_factory=dict)


class ConvertResponseData(BaseModel):
    file_id: str
    progress: int
    skill_file_path: str | None = None
    download_url: str | None = None
    status: str
    error_msg: str | None = None


class BatchConvertRequest(BaseModel):
    file_ids: list[str]
    user_id: str | None = None


class BatchDownloadRequest(BaseModel):
    skill_file_paths: list[str]

