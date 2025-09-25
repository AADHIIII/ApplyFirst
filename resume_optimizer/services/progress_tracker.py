"""Progress tracking system for real-time status updates."""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Set
from dataclasses import dataclass, field
from enum import Enum
import uuid
import weakref

logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    """Task execution status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ProgressStep:
    """Individual progress step."""
    id: str
    name: str
    description: str
    status: TaskStatus = TaskStatus.PENDING
    progress: float = 0.0  # 0.0 to 1.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def duration(self) -> Optional[timedelta]:
        """Get step duration if completed."""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None
    
    @property
    def is_active(self) -> bool:
        """Check if step is currently active."""
        return self.status == TaskStatus.RUNNING
    
    @property
    def is_completed(self) -> bool:
        """Check if step is completed successfully."""
        return self.status == TaskStatus.COMPLETED


@dataclass
class ProgressTracker:
    """Tracks progress of a multi-step operation."""
    id: str
    name: str
    steps: List[ProgressStep] = field(default_factory=list)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: TaskStatus = TaskStatus.PENDING
    
    @property
    def overall_progress(self) -> float:
        """Calculate overall progress (0.0 to 1.0)."""
        if not self.steps:
            return 0.0
        
        total_progress = sum(step.progress for step in self.steps)
        return min(1.0, total_progress / len(self.steps))
    
    @property
    def current_step(self) -> Optional[ProgressStep]:
        """Get the currently active step."""
        for step in self.steps:
            if step.is_active:
                return step
        return None
    
    @property
    def completed_steps(self) -> List[ProgressStep]:
        """Get all completed steps."""
        return [step for step in self.steps if step.is_completed]
    
    @property
    def duration(self) -> Optional[timedelta]:
        """Get total duration if completed."""
        if self.started_at and self.completed_at:
            return self.completed_at - self.started_at
        return None
    
    @property
    def estimated_completion(self) -> Optional[datetime]:
        """Estimate completion time based on current progress."""
        if not self.started_at or self.overall_progress <= 0:
            return None
        
        elapsed = datetime.now() - self.started_at
        estimated_total = elapsed / self.overall_progress
        return self.started_at + estimated_total


class ProgressManager:
    """Manages multiple progress trackers with real-time updates."""
    
    def __init__(self):
        """Initialize progress manager."""
        self._trackers: Dict[str, ProgressTracker] = {}
        self._subscribers: Dict[str, Set[Callable]] = {}
        self._lock = asyncio.Lock()
        
        # Cleanup task for old trackers
        self._cleanup_task = asyncio.create_task(self._periodic_cleanup())
        
        # Use weak reference to avoid circular references
        self._finalizer = weakref.finalize(self, self._cleanup)
    
    def _cleanup(self):
        """Cleanup method called on garbage collection."""
        if hasattr(self, '_cleanup_task') and not self._cleanup_task.done():
            self._cleanup_task.cancel()
    
    async def create_tracker(self, name: str, steps: List[str]) -> str:
        """Create a new progress tracker.
        
        Args:
            name: Name of the operation
            steps: List of step names
            
        Returns:
            Tracker ID
        """
        tracker_id = str(uuid.uuid4())
        
        progress_steps = [
            ProgressStep(
                id=f"{tracker_id}_{i}",
                name=step_name,
                description=step_name
            )
            for i, step_name in enumerate(steps)
        ]
        
        tracker = ProgressTracker(
            id=tracker_id,
            name=name,
            steps=progress_steps
        )
        
        async with self._lock:
            self._trackers[tracker_id] = tracker
            self._subscribers[tracker_id] = set()
        
        logger.info(f"Created progress tracker: {name} ({tracker_id})")
        return tracker_id
    
    async def start_tracker(self, tracker_id: str) -> None:
        """Start tracking progress.
        
        Args:
            tracker_id: ID of the tracker to start
        """
        async with self._lock:
            if tracker_id in self._trackers:
                tracker = self._trackers[tracker_id]
                tracker.started_at = datetime.now()
                tracker.status = TaskStatus.RUNNING
                
                await self._notify_subscribers(tracker_id, tracker)
                logger.info(f"Started progress tracker: {tracker.name}")
    
    async def start_step(self, tracker_id: str, step_index: int) -> None:
        """Start a specific step.
        
        Args:
            tracker_id: ID of the tracker
            step_index: Index of the step to start
        """
        async with self._lock:
            if tracker_id in self._trackers:
                tracker = self._trackers[tracker_id]
                if 0 <= step_index < len(tracker.steps):
                    step = tracker.steps[step_index]
                    step.status = TaskStatus.RUNNING
                    step.started_at = datetime.now()
                    
                    await self._notify_subscribers(tracker_id, tracker)
                    logger.debug(f"Started step: {step.name}")
    
    async def update_step_progress(self, tracker_id: str, step_index: int, progress: float, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Update progress of a specific step.
        
        Args:
            tracker_id: ID of the tracker
            step_index: Index of the step to update
            progress: Progress value (0.0 to 1.0)
            metadata: Optional metadata to attach
        """
        async with self._lock:
            if tracker_id in self._trackers:
                tracker = self._trackers[tracker_id]
                if 0 <= step_index < len(tracker.steps):
                    step = tracker.steps[step_index]
                    step.progress = max(0.0, min(1.0, progress))
                    
                    if metadata:
                        step.metadata.update(metadata)
                    
                    await self._notify_subscribers(tracker_id, tracker)
    
    async def complete_step(self, tracker_id: str, step_index: int, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Mark a step as completed.
        
        Args:
            tracker_id: ID of the tracker
            step_index: Index of the step to complete
            metadata: Optional metadata to attach
        """
        async with self._lock:
            if tracker_id in self._trackers:
                tracker = self._trackers[tracker_id]
                if 0 <= step_index < len(tracker.steps):
                    step = tracker.steps[step_index]
                    step.status = TaskStatus.COMPLETED
                    step.progress = 1.0
                    step.completed_at = datetime.now()
                    
                    if metadata:
                        step.metadata.update(metadata)
                    
                    await self._notify_subscribers(tracker_id, tracker)
                    logger.debug(f"Completed step: {step.name}")
                    
                    # Check if all steps are completed
                    if all(s.status == TaskStatus.COMPLETED for s in tracker.steps):
                        await self._complete_tracker(tracker_id)
    
    async def fail_step(self, tracker_id: str, step_index: int, error: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Mark a step as failed.
        
        Args:
            tracker_id: ID of the tracker
            step_index: Index of the step that failed
            error: Error message
            metadata: Optional metadata to attach
        """
        async with self._lock:
            if tracker_id in self._trackers:
                tracker = self._trackers[tracker_id]
                if 0 <= step_index < len(tracker.steps):
                    step = tracker.steps[step_index]
                    step.status = TaskStatus.FAILED
                    step.error = error
                    step.completed_at = datetime.now()
                    
                    if metadata:
                        step.metadata.update(metadata)
                    
                    # Mark tracker as failed
                    tracker.status = TaskStatus.FAILED
                    tracker.completed_at = datetime.now()
                    
                    await self._notify_subscribers(tracker_id, tracker)
                    logger.error(f"Step failed: {step.name} - {error}")
    
    async def _complete_tracker(self, tracker_id: str) -> None:
        """Mark tracker as completed.
        
        Args:
            tracker_id: ID of the tracker to complete
        """
        if tracker_id in self._trackers:
            tracker = self._trackers[tracker_id]
            tracker.status = TaskStatus.COMPLETED
            tracker.completed_at = datetime.now()
            
            await self._notify_subscribers(tracker_id, tracker)
            logger.info(f"Completed progress tracker: {tracker.name} (duration: {tracker.duration})")
    
    async def get_tracker(self, tracker_id: str) -> Optional[ProgressTracker]:
        """Get tracker by ID.
        
        Args:
            tracker_id: ID of the tracker
            
        Returns:
            ProgressTracker or None if not found
        """
        async with self._lock:
            return self._trackers.get(tracker_id)
    
    async def subscribe(self, tracker_id: str, callback: Callable[[ProgressTracker], None]) -> None:
        """Subscribe to progress updates.
        
        Args:
            tracker_id: ID of the tracker to subscribe to
            callback: Callback function to call on updates
        """
        async with self._lock:
            if tracker_id in self._subscribers:
                self._subscribers[tracker_id].add(callback)
                logger.debug(f"Added subscriber to tracker: {tracker_id}")
    
    async def unsubscribe(self, tracker_id: str, callback: Callable[[ProgressTracker], None]) -> None:
        """Unsubscribe from progress updates.
        
        Args:
            tracker_id: ID of the tracker to unsubscribe from
            callback: Callback function to remove
        """
        async with self._lock:
            if tracker_id in self._subscribers:
                self._subscribers[tracker_id].discard(callback)
                logger.debug(f"Removed subscriber from tracker: {tracker_id}")
    
    async def _notify_subscribers(self, tracker_id: str, tracker: ProgressTracker) -> None:
        """Notify all subscribers of progress update.
        
        Args:
            tracker_id: ID of the tracker
            tracker: Updated tracker instance
        """
        if tracker_id in self._subscribers:
            for callback in self._subscribers[tracker_id]:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(tracker)
                    else:
                        callback(tracker)
                except Exception as e:
                    logger.error(f"Error in progress callback: {e}")
    
    async def _periodic_cleanup(self) -> None:
        """Periodically clean up old trackers."""
        while True:
            try:
                await asyncio.sleep(3600)  # Run every hour
                await self._cleanup_old_trackers()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in progress cleanup: {e}")
    
    async def _cleanup_old_trackers(self) -> None:
        """Remove trackers older than 24 hours."""
        cutoff_time = datetime.now() - timedelta(hours=24)
        
        async with self._lock:
            trackers_to_remove = []
            
            for tracker_id, tracker in self._trackers.items():
                if (tracker.completed_at and tracker.completed_at < cutoff_time) or \
                   (tracker.started_at and tracker.started_at < cutoff_time and tracker.status != TaskStatus.RUNNING):
                    trackers_to_remove.append(tracker_id)
            
            for tracker_id in trackers_to_remove:
                del self._trackers[tracker_id]
                if tracker_id in self._subscribers:
                    del self._subscribers[tracker_id]
            
            if trackers_to_remove:
                logger.info(f"Cleaned up {len(trackers_to_remove)} old progress trackers")
    
    async def get_all_trackers(self) -> Dict[str, ProgressTracker]:
        """Get all active trackers.
        
        Returns:
            Dictionary of all trackers
        """
        async with self._lock:
            return self._trackers.copy()
    
    async def cancel_tracker(self, tracker_id: str) -> None:
        """Cancel a tracker.
        
        Args:
            tracker_id: ID of the tracker to cancel
        """
        async with self._lock:
            if tracker_id in self._trackers:
                tracker = self._trackers[tracker_id]
                tracker.status = TaskStatus.CANCELLED
                tracker.completed_at = datetime.now()
                
                # Cancel any running steps
                for step in tracker.steps:
                    if step.status == TaskStatus.RUNNING:
                        step.status = TaskStatus.CANCELLED
                        step.completed_at = datetime.now()
                
                await self._notify_subscribers(tracker_id, tracker)
                logger.info(f"Cancelled progress tracker: {tracker.name}")


# Global progress manager
_progress_manager: Optional[ProgressManager] = None


def get_progress_manager() -> ProgressManager:
    """Get or create the global progress manager."""
    global _progress_manager
    if _progress_manager is None:
        _progress_manager = ProgressManager()
    return _progress_manager


# Context manager for automatic progress tracking
class ProgressContext:
    """Context manager for automatic progress tracking."""
    
    def __init__(self, name: str, steps: List[str]):
        """Initialize progress context.
        
        Args:
            name: Name of the operation
            steps: List of step names
        """
        self.name = name
        self.steps = steps
        self.tracker_id: Optional[str] = None
        self.current_step_index = -1
        self.manager = get_progress_manager()
    
    async def __aenter__(self):
        """Enter the context."""
        self.tracker_id = await self.manager.create_tracker(self.name, self.steps)
        await self.manager.start_tracker(self.tracker_id)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Exit the context."""
        if self.tracker_id:
            if exc_type is not None:
                # Mark current step as failed if there's an exception
                if self.current_step_index >= 0:
                    await self.manager.fail_step(
                        self.tracker_id,
                        self.current_step_index,
                        str(exc_val) if exc_val else "Unknown error"
                    )
            else:
                # Complete any remaining steps
                for i in range(self.current_step_index + 1, len(self.steps)):
                    await self.manager.complete_step(self.tracker_id, i)
    
    async def start_step(self, step_name: str) -> int:
        """Start the next step.
        
        Args:
            step_name: Name of the step to start
            
        Returns:
            Step index
        """
        if self.tracker_id:
            # Complete previous step if any
            if self.current_step_index >= 0:
                await self.manager.complete_step(self.tracker_id, self.current_step_index)
            
            # Start next step
            self.current_step_index += 1
            if self.current_step_index < len(self.steps):
                await self.manager.start_step(self.tracker_id, self.current_step_index)
                return self.current_step_index
        
        return -1
    
    async def update_progress(self, progress: float, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Update current step progress.
        
        Args:
            progress: Progress value (0.0 to 1.0)
            metadata: Optional metadata
        """
        if self.tracker_id and self.current_step_index >= 0:
            await self.manager.update_step_progress(
                self.tracker_id,
                self.current_step_index,
                progress,
                metadata
            )
    
    @property
    def id(self) -> Optional[str]:
        """Get tracker ID."""
        return self.tracker_id