from dataclasses import dataclass


@dataclass
class User:
    id: int
    name: str
    role: str


@dataclass
class Order:
    id: int
    user_id: int
    product: str
