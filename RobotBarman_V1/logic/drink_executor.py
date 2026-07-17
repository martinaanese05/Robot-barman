"""
Drink Execution Engine - Executes complete drink-making workflow.
Implements the 5-phase logic: Init → Pick Up Glass → Fill → Mix → Serve → Return Home
"""

import time
from typing import Callable, Optional, List, Dict
from data.models import Drink, Point
import config


class DrinkExecutor:
    """Executes the complete drink-making workflow using recorded points."""

    def __init__(self, robot, points: List[Point], bottles: List,
                 update_callback: Optional[Callable] = None,
                 timings: Optional[Dict[str, float]] = None):
        """Initialize drink executor.
        
        Args:
            robot: Connected robot instance
            points: List of Point objects with recorded positions
            bottles: List of Bottle objects
            update_callback: Function to call with status updates
            timings: Optional dict overriding the movement timing (seconds).
                     Recognised keys: 'move_wait', 'move_pause', 'dispense_pause'.
                     Missing keys fall back to the defaults in config.py.
        """
        self.robot = robot
        self.points = points
        self.bottles = bottles
        self.update_callback = update_callback
        self.point_map = {p.name: p for p in points}

        # Movement timing - taken from the web Setup page when provided,
        # otherwise from the config defaults.
        timings = timings or {}
        self.move_wait = float(timings.get("move_wait", config.MOVE_WAIT_TIME))
        self.move_pause = float(timings.get("move_pause", config.MOVE_PAUSE))
        self.dispense_pause = float(timings.get("dispense_pause", config.DISPENSE_PAUSE))

    def _log(self, message: str):
        """Log message and call update callback."""
        print(f"[EXECUTOR] {message}")
        if self.update_callback:
            self.update_callback(message)

    def _ensure_motion_ready(self):
        """Clear errors and (re)enable the robot so MovJ commands will run.

        The gripper scripts close and reopen the dashboard socket; without this
        the arm can stay in a state where motion commands are silently ignored
        (symptom: gripper initialises but the arm never moves).
        """
        try:
            self.robot.clear_errors()
            dash = getattr(self.robot, "dashboard", None)
            if dash is not None:
                dash.EnableRobot()
                time.sleep(1.0)
            self._log("Arm armed for motion (errors cleared, robot enabled)")
        except Exception as e:
            self._log(f"⚠️  Could not re-arm robot for motion: {e}")

    def _move_to_point(self, point_name: str) -> bool:
        """Move robot to a named point. Skip if not recorded.
        
        Args:
            point_name: Name of the point to move to
            
        Returns:
            True if successful or skipped, False on error
        """
        if point_name not in self.point_map:
            self._log(f"⚠️  Point not found: {point_name}")
            return False

        point = self.point_map[point_name]
        
        # If point not recorded, skip it
        if not point.recorded or point.joints is None:
            self._log(f"⊘ Point not recorded (skipping): {point_name}")
            return True  # Not an error, just skip
        
        self._log(f"→ {point_name}")
        try:
            self.robot.move_to_angles(point.joints, wait_time=self.move_wait)
            time.sleep(self.move_pause)
            return True
        except Exception as e:
            self._log(f"❌ Failed to move to {point_name}: {e}")
            return False

    def execute_drink(self, drink: Drink) -> bool:
        """Execute complete drink-making workflow.
        
        Args:
            drink: Drink object with name and ingredients
            
        Returns:
            True if successful, False otherwise
        """
        try:
            self._log(f"\n{'='*60}")
            self._log(f"🍹 EXECUTING DRINK: {drink.name}")
            self._log(f"{'='*60}\n")
            
            # Verify robot connection
            if not self.robot or not self.robot.connected:
                self._log("❌ Robot not connected!")
                return False
            
            # Verify points exist
            if not self.points:
                self._log("❌ No points recorded!")
                return False
            
            # ═══════════════════════════════════════════════════════════════
            # PHASE 0: INITIALIZATION
            # ═══════════════════════════════════════════════════════════════
            self._log("\n📍 PHASE 0: INITIALIZATION")
            self._log("─" * 60)
            
            if not self._move_to_point("Home Position"):
                self._log("⚠️  Home Position not available")
            
            try:
                self._log("Initializing gripper...")
                self.robot._run_gripper_script("gripper_init")
                time.sleep(5)  # Init needs time to complete
                self._log("Opening gripper...")
                self.robot.open_gripper()
            except Exception as e:
                self._log(f"⚠️  Error opening gripper: {e}")

            # The gripper scripts close/reopen the dashboard, which can leave the
            # arm in a non-motion state. Re-arm it so the moves below actually run.
            self._ensure_motion_ready()
            
            # ═══════════════════════════════════════════════════════════════
            # PHASE 1: PICK UP GLASS
            # ═══════════════════════════════════════════════════════════════
            self._log("\n🥤 PHASE 1: PICK UP GLASS")
            self._log("─" * 60)

            # Two start points before reaching for the glass
            self._move_to_point("Start - Point 1")
            self._move_to_point("Start - Point 2")

            if not self._move_to_point("Glass - Approach"):
                return False
            
            if not self._move_to_point("Glass - Grasp (gripper closes)"):
                return False
            
            self._log("Closing gripper (grabbing glass)...")
            try:
                self.robot.close_gripper()
            except Exception as e:
                self._log(f"❌ Error closing gripper: {e}")
                return False
            
            if not self._move_to_point("Glass - Lift"):
                return False
            
            self._log("✓ Glass picked up and in hand!")
            
            if not self._move_to_point("Glass - Move to Table"):
                pass  # Optional
            
            if not self._move_to_point("Glass - Place Down"):
                pass  # Optional
            
            # ═══════════════════════════════════════════════════════════════
            # PHASE 2: FILL GLASS
            # ═══════════════════════════════════════════════════════════════
            self._log("\n🍸 PHASE 2: FILL GLASS")
            self._log("─" * 60)
            
            if not drink.ingredients:
                self._log("⚠️  No ingredients in drink!")
                return False
            
            for ingredient in drink.ingredients:
                bottle_id = ingredient.bottle_id
                bottle_name = ingredient.bottle_name
                shots_needed = ingredient.shots
                
                self._log(f"\nBottle #{bottle_id} ({bottle_name}): {shots_needed} shot(s)")
                
                # Find bottle in list
                bottle = next((b for b in self.bottles if b.id == bottle_id), None)
                if not bottle:
                    self._log(f"❌ Bottle {bottle_id} not found!")
                    return False

                slot = getattr(bottle, "slot", 0)
                if not slot:
                    self._log(f"⚠️  {bottle_name} has no station slot assigned - skipping")
                    continue
                
                # Check if enough liquid
                shot_ml = config.SHOT_SIZE_ML
                needed_ml = shots_needed * shot_ml
                if bottle.current_volume_ml < needed_ml:
                    self._log(f"❌ Not enough {bottle_name}! Need {needed_ml}ml, have {bottle.current_volume_ml}ml")
                    return False
                
                # Always return to the SAFE point before approaching any
                # dispenser, so the arm never travels station-to-station
                # directly: safe -> under N -> pour N -> under N -> safe -> ...
                self._move_to_point("Safe Point")

                # Execute each shot at this bottle's station (slot)
                dispensed_so_far = 0  # display-only running total for this bottle
                for shot_num in range(shots_needed):
                    self._log(f"  Shot {shot_num + 1}/{shots_needed} at station {slot}...")
                    
                    # Approach the bottle station
                    self._move_to_point(f"Bottle {slot} - Approach")
                    # Move to the pour position
                    self._move_to_point(f"Bottle {slot} - Pour")
                    
                    # Press glass up into dispenser
                    self._log(f"    Dispensing...")
                    try:
                        self._press_glass_into_dispenser()
                        time.sleep(self.dispense_pause)  # Wait for liquid to flow
                    except Exception as e:
                        self._log(f"⚠️  Error during dispense: {e}")

                    # NOTE: inventory is deducted once, after the drink completes,
                    # by SetupController.use_shots() (config.SHOT_SIZE_ml per shot).
                    # We do NOT subtract here too, otherwise every shot would be
                    # counted twice. This line is display-only (projected remaining).
                    dispensed_so_far += shot_ml
                    projected = bottle.current_volume_ml - dispensed_so_far
                    self._log(f"    ✓ {shot_ml}ml dispensed ({projected:.0f}ml remaining)")
                    
                    # Back off to the approach position before the next move
                    self._move_to_point(f"Bottle {slot} - Approach")
            
            # After the LAST pour, return to the safe point too.
            self._move_to_point("Safe Point")

            self._log(f"\n✓ Glass filled!")
            
            # ═══════════════════════════════════════════════════════════════
            # PHASE 4: SERVE THE DRINK
            # ═══════════════════════════════════════════════════════════════
            self._log("\n🎁 PHASE 4: SERVE THE DRINK")
            self._log("─" * 60)
            
            if not self._move_to_point("Serve - Grasp Glass"):
                self._log("⚠️  Serve - Grasp Glass not recorded")
            
            if not self._move_to_point("Serve - Move to Customer"):
                self._log("⚠️  Serve - Move to Customer not recorded")
            
            if not self._move_to_point("Serve - Place Glass (gripper opens)"):
                self._log("⚠️  Serve - Place Glass not recorded")
            
            self._log("Opening gripper (releasing glass)...")
            try:
                self.robot.open_gripper()
            except Exception as e:
                self._log(f"⚠️  Error opening gripper: {e}")
            
            self._log("✓ Drink served to customer!")
            
            # ═══════════════════════════════════════════════════════════════
            # PHASE 5: RETURN HOME
            # ═══════════════════════════════════════════════════════════════
            self._log("\n🏠 PHASE 5: RETURN HOME")
            self._log("─" * 60)
            
            if not self._move_to_point("Return - Home Position"):
                self._log("⚠️  Return - Home Position not recorded")

            # Final move: settle at the actual Home Position to end the cycle.
            self._move_to_point("Home Position")

            self._log("✓ Robot returned to home!")
            
            # ═══════════════════════════════════════════════════════════════
            # COMPLETE
            # ═══════════════════════════════════════════════════════════════
            self._log(f"\n{'='*60}")
            self._log(f"✅ {drink.name.upper()} COMPLETED SUCCESSFULLY! 🍹")
            self._log(f"{'='*60}\n")
            
            return True
            
        except Exception as e:
            self._log(f"\n❌ Unexpected error: {e}")
            import traceback
            traceback.print_exc()
            
            # Try to return to home on error
            try:
                self._log("\nAttempting error recovery...")
                self._move_to_point("Home Position")
                self.robot.open_gripper()
                self._log("✓ Robot recovered to home position")
            except:
                self._log("⚠️  Could not recover to home")
            
            return False

    def _press_glass_into_dispenser(self):
        """Simulate pressing glass into dispenser.
        
        In real implementation, this would:
        1. Move gripper up slightly
        2. Wait for liquid to dispense
        3. Move gripper down slightly
        """
        # Simulated press - actual implementation would use precise movements
        pass


def execute_drink_from_ui(
    drink: Drink,
    robot,
    points: List[Point],
    bottles: List,
    status_callback: Optional[Callable] = None,
    timings: Optional[Dict[str, float]] = None
) -> bool:
    """Convenient function to execute a drink from UI.
    
    Args:
        drink: The drink to make
        robot: Connected robot instance
        points: List of recorded points
        bottles: List of bottle objects
        status_callback: Function to call with status updates
        timings: Optional movement-timing overrides (see DrinkExecutor)
        
    Returns:
        True if successful, False otherwise
    """
    executor = DrinkExecutor(robot, points, bottles, status_callback, timings)
    return executor.execute_drink(drink)
