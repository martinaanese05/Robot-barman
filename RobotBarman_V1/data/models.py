"""
Data models for Robot Barman application.
"""

from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict
import json


@dataclass
class Point:
    """Represents a robot arm position."""
    name: str
    joints: Optional[List[float]] = None
    recorded: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "joints": self.joints,
            "recorded": self.recorded
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> 'Point':
        return Point(
            name=data.get("name", ""),
            joints=data.get("joints"),
            recorded=data.get("recorded", False)
        )


@dataclass
class Bottle:
    """Represents a liquid bottle."""
    id: int
    name: str
    content: str
    initial_volume_ml: float
    current_volume_ml: float = None  # FEATURE #2: Track current volume
    slot: int = 0  # physical station number 1-8 (maps to its taught points)

    def __post_init__(self):
        """Initialize current volume if not set."""
        if self.current_volume_ml is None:
            self.current_volume_ml = self.initial_volume_ml

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "content": self.content,
            "initial_volume_ml": self.initial_volume_ml,
            "current_volume_ml": self.current_volume_ml,
            "slot": self.slot
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> 'Bottle':
        return Bottle(
            id=data.get("id", 0),
            name=data.get("name", ""),
            content=data.get("content", ""),
            initial_volume_ml=float(data.get("initial_volume_ml", 0)),
            current_volume_ml=float(data.get("current_volume_ml", data.get("initial_volume_ml", 0))),
            slot=int(data.get("slot", 0))
        )


@dataclass
class Ingredient:
    """Represents an ingredient in a drink recipe."""
    bottle_id: int
    bottle_name: str
    shots: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bottle_id": self.bottle_id,
            "bottle_name": self.bottle_name,
            "shots": self.shots
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> 'Ingredient':
        return Ingredient(
            bottle_id=data.get("bottle_id", 0),
            bottle_name=data.get("bottle_name", ""),
            shots=data.get("shots", 1)
        )


@dataclass
class Drink:
    """Represents a drink recipe."""
    id: int
    name: str
    ingredients: List[Ingredient]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "ingredients": [ing.to_dict() for ing in self.ingredients]
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> 'Drink':
        ingredients = [
            Ingredient.from_dict(ing) for ing in data.get("ingredients", [])
        ]
        return Drink(
            id=data.get("id", 0),
            name=data.get("name", ""),
            ingredients=ingredients
        )

    def validate(self) -> bool:
        """Validate drink constraints: max 3 ingredients, max 2 shots each."""
        if len(self.ingredients) > 3:
            return False
        if any(ing.shots > 2 for ing in self.ingredients):
            return False
        return True

    def get_summary(self) -> str:
        """Get a human-readable summary of the drink."""
        parts = []
        for ing in self.ingredients:
            shot_word = "shot" if ing.shots == 1 else "shots"
            parts.append(f"{ing.shots} {shot_word} of {ing.bottle_name}")
        return ", ".join(parts)
