"""
Setup Controller for managing setup workflow logic.
"""

from typing import List, Optional
import config
from data.models import Point, Bottle, Drink, Ingredient
from data.data_manager import DataManager


class SetupController:
    """Manages the setup workflow and data operations."""

    def __init__(self):
        """Initialize the setup controller."""
        self.data_manager = DataManager()
        self.points: List[Point] = self._create_workflow_points()
        self.bottles: List[Bottle] = []
        self.drinks: List[Drink] = []
        self.session_dir: Optional[str] = None
        self.robot = None  # Will be set by SetupPage1 when robot is initialized
        self._next_bottle_id = 1
        self._next_drink_id = 1

    def _create_workflow_points(self) -> List[Point]:
        """Create points organized by workflow groups.

        Layout: Home (1) + Pick up glass (5) + 8 bottle stations x 2 (16)
        + Serve & return (4). Each bottle's `slot` (1-8) maps to its station
        points "Bottle N - Approach" / "Bottle N - Pour".
        """
        points = [
            # HOME
            Point(name="Home Position", joints=None, recorded=False),
            # START - 2 points before picking up the glass
            Point(name="Start - Point 1", joints=None, recorded=False),
            Point(name="Start - Point 2", joints=None, recorded=False),
            # PICK UP GLASS (5)
            Point(name="Glass - Approach", joints=None, recorded=False),
            Point(name="Glass - Grasp (gripper closes)", joints=None, recorded=False),
            Point(name="Glass - Lift", joints=None, recorded=False),
            Point(name="Glass - Move to Table", joints=None, recorded=False),
            Point(name="Glass - Place Down", joints=None, recorded=False),
        ]
        # SAFE POINT - neutral pose the arm returns to before/after each
        # bottle station (and after the final pour) to avoid cross-station
        # collisions: safe -> under N -> pour N -> under N -> safe -> ...
        points.append(Point(name="Safe Point", joints=None, recorded=False))
        # BOTTLE STATIONS - 8 bottles x 2 points = 16
        for n in range(1, config.MAX_BOTTLES + 1):
            points.append(Point(name=f"Bottle {n} - Approach", joints=None, recorded=False))
            points.append(Point(name=f"Bottle {n} - Pour", joints=None, recorded=False))
        # SERVE & RETURN (4)
        points += [
            Point(name="Serve - Grasp Glass", joints=None, recorded=False),
            Point(name="Serve - Move to Customer", joints=None, recorded=False),
            Point(name="Serve - Place Glass (gripper opens)", joints=None, recorded=False),
            Point(name="Return - Home Position", joints=None, recorded=False),
        ]
        return points

    def start_new_session(self) -> str:
        """Start a new setup session."""
        self.points = self._create_workflow_points()
        self.bottles = []
        self.drinks = []
        self._next_bottle_id = 1
        self._next_drink_id = 1
        self.session_dir = self.data_manager.create_new_session()
        return self.session_dir

    def load_session(self, session_dir: str):
        """Load an existing session."""
        self.session_dir = session_dir
        loaded_points = self.data_manager.load_points(session_dir)
        # Always keep the proper named workflow; overlay any saved recordings
        # by matching point name. This prevents points showing up as generic
        # "Point N" when a setup is missing/old, and keeps names consistent.
        saved = {p.name: p for p in loaded_points}
        # Migrate old point names so previously-recorded setups still map.
        ALIASES = {
            "Glass - Grasp": "Glass - Grasp (gripper closes)",
            "Serve - Place Glass": "Serve - Place Glass (gripper opens)",
        }
        for old, new in ALIASES.items():
            if old in saved and new not in saved:
                saved[new] = saved[old]
        self.points = self._create_workflow_points()
        for p in self.points:
            if p.name in saved and saved[p.name].recorded and saved[p.name].joints:
                p.joints = saved[p.name].joints
                p.recorded = True
        self.bottles = self.data_manager.load_bottles(session_dir)
        self.drinks = self.data_manager.load_drinks(session_dir)

        # Update IDs
        if self.bottles:
            self._next_bottle_id = max(b.id for b in self.bottles) + 1
        if self.drinks:
            self._next_drink_id = max(d.id for d in self.drinks) + 1

    # Points Operations
    def record_point(self, point_name: str, joints: List[float]) -> bool:
        """Record joint angles for a point."""
        if len(joints) != config.JOINTS_PER_POINT:
            return False

        for point in self.points:
            if point.name == point_name:
                point.joints = joints
                point.recorded = True
                return True
        return False

    def reset_point(self, point_name: str) -> bool:
        """Reset a point to unrecorded state."""
        for point in self.points:
            if point.name == point_name:
                point.joints = None
                point.recorded = False
                return True
        return False

    def reset_all_points(self) -> bool:
        """Reset all points."""
        for point in self.points:
            point.joints = None
            point.recorded = False
        return True

    def get_point(self, point_name: str) -> Optional[Point]:
        """Get a point by name."""
        for point in self.points:
            if point.name == point_name:
                return point
        return None

    # Bottles Operations
    def add_bottle(self, name: str, content: str, volume_ml: float, slot: int = 0) -> bool:
        """Add a new bottle.

        `slot` (1-8) is the physical station; each slot maps to the taught
        points "Bottle N - Approach"/"Bottle N - Pour". Slots must be unique.
        """
        # Validate constraints
        if len(self.bottles) >= config.MAX_BOTTLES:
            return False
        if not name or volume_ml < 0:
            return False

        # Check for duplicate names
        if any(b.name == name for b in self.bottles):
            return False

        # Validate / de-duplicate slot
        if slot:
            if slot < 1 or slot > config.MAX_BOTTLES:
                return False
            if any(b.slot == slot for b in self.bottles):
                return False

        bottle = Bottle(
            id=self._next_bottle_id,
            name=name,
            content=content,
            initial_volume_ml=volume_ml,
            slot=slot
        )
        self.bottles.append(bottle)
        self._next_bottle_id += 1
        return True

    def next_free_slot(self) -> int:
        """Return the lowest unused station slot (1-8), or 0 if all taken."""
        used = {b.slot for b in self.bottles}
        for n in range(1, config.MAX_BOTTLES + 1):
            if n not in used:
                return n
        return 0

    def remove_bottle(self, bottle_id: int) -> bool:
        """Remove a bottle by ID."""
        self.bottles = [b for b in self.bottles if b.id != bottle_id]
        # Also remove from all drinks
        for drink in self.drinks:
            drink.ingredients = [ing for ing in drink.ingredients if ing.bottle_id != bottle_id]
        return True

    def get_bottles(self) -> List[Bottle]:
        """Get all bottles."""
        return self.bottles

    def can_add_bottle(self) -> bool:
        """Check if more bottles can be added."""
        return len(self.bottles) < config.MAX_BOTTLES

    # Drinks Operations
    def add_drink(self, name: str, ingredients: List[Ingredient]) -> bool:
        """Add a new drink."""
        # Validate
        if not name or not ingredients:
            return False

        drink = Drink(
            id=self._next_drink_id,
            name=name,
            ingredients=ingredients
        )

        if not drink.validate():
            return False

        self.drinks.append(drink)
        self._next_drink_id += 1
        return True

    def remove_drink(self, drink_id: int) -> bool:
        """Remove a drink by ID."""
        self.drinks = [d for d in self.drinks if d.id != drink_id]
        return True

    def get_drinks(self) -> List[Drink]:
        """Get all drinks."""
        return self.drinks

    # FEATURE #2: Inventory tracking methods
    def get_shots_available(self, bottle_id: int) -> int:
        """Get available shots for a bottle based on current volume."""
        for bottle in self.bottles:
            if bottle.id == bottle_id:
                return int(bottle.current_volume_ml / config.SHOT_SIZE_ML)
        return 0

    def can_make_drink(self, drink: Drink) -> tuple:
        """Check if drink can be made. Returns (can_make, reason)."""
        for ingredient in drink.ingredients:
            shots_available = self.get_shots_available(ingredient.bottle_id)
            if shots_available < ingredient.shots:
                bottle = next((b for b in self.bottles if b.id == ingredient.bottle_id), None)
                bottle_name = bottle.name if bottle else f"Bottle {ingredient.bottle_id}"
                return False, f"Not enough {bottle_name} (need {ingredient.shots} shots, have {shots_available})"
        return True, ""

    def use_shots(self, drink: Drink) -> bool:
        """Deduct shots from bottles. Returns True if successful."""
        for ingredient in drink.ingredients:
            for bottle in self.bottles:
                if bottle.id == ingredient.bottle_id:
                    bottle.current_volume_ml -= ingredient.shots * config.SHOT_SIZE_ML
                    if bottle.current_volume_ml < 0:
                        bottle.current_volume_ml = 0
        return True

    def refill_bottle(self, bottle_id: int, new_volume_ml: float) -> bool:
        """Refill a bottle with new volume."""
        for bottle in self.bottles:
            if bottle.id == bottle_id:
                bottle.current_volume_ml = new_volume_ml
                return True
        return False

    def get_low_bottles(self) -> List[Bottle]:
        """Get bottles with less than 1 shot remaining."""
        return [b for b in self.bottles if b.current_volume_ml < config.SHOT_SIZE_ML]

    # Session Persistence
    def save_session(self) -> bool:
        """Save all session data."""
        if not self.session_dir:
            self.session_dir = self.data_manager.create_new_session()

        self.data_manager.save_session(
            self.points,
            self.bottles,
            self.drinks,
            self.session_dir
        )
        return True
