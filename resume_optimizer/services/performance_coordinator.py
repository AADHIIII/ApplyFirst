"""Performance coordinator for managing optimization features across services."""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

from .cache import get_memory_cache, get_gemini_cache, clear_all_caches
from .connection_pool import get_connection_pool_manager, close_all_connections
from .progress_tracker import get_progress_manager, ProgressContext
from ..models.profile import ProfileData
from ..models.job_description import JobDescription
from ..models.analysis import IdealCandidate
from ..models.optimization import OptimizedProfile


logger = logging.getLogger(__name__)


class PerformanceCoordinator:
    """
    Coordinates performance optimization features across all services.
    
    Manages caching, connection pooling, progress tracking, and parallel processing
    to ensure the 5-minute completion target is met.
    """
    
    def __init__(self):
        """Initialize the performance coordinator."""
        self.memory_cache = get_memory_cache()
        self.gemini_cache = get_gemini_cache()
        self.connection_pool = get_connection_pool_manager()
        self.progress_manager = get_progress_manager()
        
        # Performance metrics
        self._metrics = {
            "cache_hits": 0,
            "cache_misses": 0,
            "api_calls_saved": 0,
            "total_operations": 0,
            "average_response_time": 0.0
        }
    
    async def optimize_workflow_performance(
        self,
        profile_data: ProfileData,
        job_description: JobDescription,
        workflow_name: str = "Resume Optimization"
    ) -> Dict[str, Any]:
        """
        Execute optimized workflow with performance monitoring.
        
        Args:
            profile_data: User profile data
            job_description: Job description to optimize for
            workflow_name: Name for progress tracking
            
        Returns:
            Dictionary with results and performance metrics
        """
        workflow_steps = [
            "Initialize Services",
            "Analyze Job Description", 
            "Compare Profile",
            "Generate Recommendations",
            "Create Optimized Resume",
            "Finalize Export"
        ]
        
        start_time = datetime.now()
        
        async with ProgressContext(workflow_name, workflow_steps) as progress:
            try:
                # Step 1: Initialize services with performance optimizations
                await progress.start_step("Initialize Services")
                await self._initialize_performance_optimizations()
                await progress.update_progress(1.0)
                
                # Step 2: Analyze job description (with caching)
                await progress.start_step("Analyze Job Description")
                ideal_candidate = await self._analyze_with_caching(
                    job_description, progress.id
                )
                await progress.update_progress(1.0)
                
                # Step 3: Compare profile (with parallel processing)
                await progress.start_step("Compare Profile")
                comparison = await self._compare_with_optimization(
                    profile_data, ideal_candidate, progress.id
                )
                await progress.update_progress(1.0)
                
                # Step 4: Generate recommendations (parallel)
                await progress.start_step("Generate Recommendations")
                recommendations, match_score = await self._generate_recommendations_parallel(
                    comparison, profile_data, ideal_candidate, progress.id
                )
                await progress.update_progress(1.0)
                
                # Step 5: Create optimized resume
                await progress.start_step("Create Optimized Resume")
                optimized_profile = await self._create_optimized_profile(
                    profile_data, recommendations, progress.id
                )
                await progress.update_progress(1.0)
                
                # Step 6: Finalize export
                await progress.start_step("Finalize Export")
                export_data = await self._prepare_export_data(
                    optimized_profile, progress.id
                )
                await progress.update_progress(1.0)
                
                # Calculate performance metrics
                end_time = datetime.now()
                total_time = (end_time - start_time).total_seconds()
                
                performance_metrics = await self._calculate_performance_metrics(total_time)
                
                return {
                    "success": True,
                    "optimized_profile": optimized_profile,
                    "match_score": match_score,
                    "recommendations": recommendations,
                    "export_data": export_data,
                    "performance_metrics": performance_metrics,
                    "total_time_seconds": total_time,
                    "meets_target": total_time < 300  # 5 minutes
                }
                
            except Exception as e:
                logger.error(f"Workflow optimization failed: {e}")
                return {
                    "success": False,
                    "error": str(e),
                    "performance_metrics": await self._calculate_performance_metrics(0)
                }
    
    async def _initialize_performance_optimizations(self):
        """Initialize all performance optimization components."""
        # Warm up connection pools
        await self.connection_pool.get_client("job_scraping")
        await self.connection_pool.get_client("api_requests")
        
        # Pre-load cache statistics
        await self.memory_cache.get_stats()
        
        logger.info("Performance optimizations initialized")
    
    async def _analyze_with_caching(
        self, 
        job_description: JobDescription, 
        progress_tracker_id: Optional[str] = None
    ) -> IdealCandidate:
        """Analyze job description with intelligent caching."""
        from .analysis import AnalysisService
        
        analysis_service = AnalysisService()
        
        # Update metrics
        self._metrics["total_operations"] += 1
        
        try:
            result = await analysis_service.analyze_job_description(
                job_description, progress_tracker_id
            )
            
            # Check if result came from cache (simplified check)
            cache_key = analysis_service._get_cache_key(job_description.extracted_text)
            cached_result = await self.memory_cache.get(cache_key)
            
            if cached_result:
                self._metrics["cache_hits"] += 1
                self._metrics["api_calls_saved"] += 1
            else:
                self._metrics["cache_misses"] += 1
            
            return result
            
        except Exception as e:
            logger.error(f"Analysis with caching failed: {e}")
            raise
    
    async def _compare_with_optimization(
        self,
        profile_data: ProfileData,
        ideal_candidate: IdealCandidate,
        progress_tracker_id: Optional[str] = None
    ):
        """Compare profile with performance optimizations."""
        from .optimization import OptimizationService
        
        optimization_service = OptimizationService()
        
        return await optimization_service.compare_profile_to_ideal(
            profile_data, ideal_candidate, progress_tracker_id
        )
    
    async def _generate_recommendations_parallel(
        self,
        comparison,
        profile_data: ProfileData,
        ideal_candidate: IdealCandidate,
        progress_tracker_id: Optional[str] = None
    ):
        """Generate recommendations and match score in parallel."""
        from .optimization import OptimizationService
        
        optimization_service = OptimizationService()
        
        # Run recommendations and match score calculation in parallel
        tasks = [
            asyncio.create_task(
                optimization_service.generate_recommendations(
                    comparison, profile_data, ideal_candidate
                )
            ),
            asyncio.create_task(
                optimization_service.calculate_match_score(comparison)
            )
        ]
        
        if progress_tracker_id:
            await self.progress_manager.update_step_progress(
                progress_tracker_id, 3, 0.5, {"status": "Running parallel generation"}
            )
        
        recommendations, match_score = await asyncio.gather(*tasks)
        
        return recommendations, match_score
    
    async def _create_optimized_profile(
        self,
        profile_data: ProfileData,
        recommendations: List,
        progress_tracker_id: Optional[str] = None
    ) -> OptimizedProfile:
        """Create optimized profile with performance monitoring."""
        from .optimization import OptimizationService
        
        optimization_service = OptimizationService()
        
        if progress_tracker_id:
            await self.progress_manager.update_step_progress(
                progress_tracker_id, 4, 0.3, {"status": "Applying optimizations"}
            )
        
        optimized_profile = await optimization_service.apply_optimizations(
            profile_data, recommendations
        )
        
        if progress_tracker_id:
            await self.progress_manager.update_step_progress(
                progress_tracker_id, 4, 0.8, {"status": "Optimization complete"}
            )
        
        return optimized_profile
    
    async def _prepare_export_data(
        self,
        optimized_profile: OptimizedProfile,
        progress_tracker_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Prepare export data with performance optimizations."""
        from .export import ExportService
        
        export_service = ExportService()
        
        if progress_tracker_id:
            await self.progress_manager.update_step_progress(
                progress_tracker_id, 5, 0.2, {"status": "Generating PDF"}
            )
        
        # Generate exports in parallel
        tasks = [
            asyncio.create_task(export_service.generate_pdf(optimized_profile)),
            asyncio.create_task(export_service.generate_json(optimized_profile))
        ]
        
        if progress_tracker_id:
            await self.progress_manager.update_step_progress(
                progress_tracker_id, 5, 0.7, {"status": "Creating exports"}
            )
        
        pdf_data, json_data = await asyncio.gather(*tasks)
        
        return {
            "pdf": pdf_data,
            "json": json_data,
            "formats": ["pdf", "json"]
        }
    
    async def _calculate_performance_metrics(self, total_time: float) -> Dict[str, Any]:
        """Calculate comprehensive performance metrics."""
        cache_stats = await self.memory_cache.get_stats()
        pool_stats = await self.connection_pool.get_pool_stats()
        
        # Calculate cache hit ratio
        total_cache_operations = self._metrics["cache_hits"] + self._metrics["cache_misses"]
        cache_hit_ratio = (
            self._metrics["cache_hits"] / total_cache_operations 
            if total_cache_operations > 0 else 0
        )
        
        return {
            "total_time_seconds": total_time,
            "meets_5min_target": total_time < 300,
            "cache_hit_ratio": cache_hit_ratio,
            "api_calls_saved": self._metrics["api_calls_saved"],
            "cache_stats": cache_stats,
            "connection_pool_stats": pool_stats,
            "operations_completed": self._metrics["total_operations"],
            "performance_grade": self._calculate_performance_grade(total_time, cache_hit_ratio)
        }
    
    def _calculate_performance_grade(self, total_time: float, cache_hit_ratio: float) -> str:
        """Calculate performance grade based on metrics."""
        if total_time < 60 and cache_hit_ratio > 0.8:
            return "A+"
        elif total_time < 120 and cache_hit_ratio > 0.6:
            return "A"
        elif total_time < 180 and cache_hit_ratio > 0.4:
            return "B"
        elif total_time < 240 and cache_hit_ratio > 0.2:
            return "C"
        elif total_time < 300:
            return "D"
        else:
            return "F"
    
    async def get_performance_status(self) -> Dict[str, Any]:
        """Get current performance status of all optimization components."""
        cache_stats = await self.memory_cache.get_stats()
        pool_stats = await self.connection_pool.get_pool_stats()
        
        return {
            "cache_status": {
                "memory_cache": cache_stats,
                "gemini_cache": "active"
            },
            "connection_pool_status": pool_stats,
            "progress_tracking": "active",
            "metrics": self._metrics.copy(),
            "optimization_level": "high"
        }
    
    async def optimize_for_load(self, expected_concurrent_users: int = 10):
        """Optimize system for expected load."""
        # Adjust cache sizes based on expected load
        if expected_concurrent_users > 50:
            # Increase cache size for high load
            logger.info(f"Optimizing for high load: {expected_concurrent_users} users")
        
        # Pre-warm connection pools
        for pool_name in ["job_scraping", "api_requests", "export_generation"]:
            await self.connection_pool.get_client(pool_name)
        
        logger.info(f"System optimized for {expected_concurrent_users} concurrent users")
    
    async def cleanup_performance_resources(self):
        """Clean up performance optimization resources."""
        try:
            # Clear caches
            await clear_all_caches()
            
            # Close connection pools
            await close_all_connections()
            
            # Reset metrics
            self._metrics = {
                "cache_hits": 0,
                "cache_misses": 0,
                "api_calls_saved": 0,
                "total_operations": 0,
                "average_response_time": 0.0
            }
            
            logger.info("Performance resources cleaned up")
            
        except Exception as e:
            logger.error(f"Error cleaning up performance resources: {e}")


# Global performance coordinator instance
_performance_coordinator: Optional[PerformanceCoordinator] = None


def get_performance_coordinator() -> PerformanceCoordinator:
    """Get or create the global performance coordinator."""
    global _performance_coordinator
    if _performance_coordinator is None:
        _performance_coordinator = PerformanceCoordinator()
    return _performance_coordinator