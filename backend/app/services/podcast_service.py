"""
Podcast Management Service (DD-11).

Provides CRUD operations for podcasts with multi-user ownership support
via UserPodcast junction table (owner/editor/viewer roles).

Features:
- CRUD operations with user ownership validation
- Caster assignment validation
- Collaboration management (owner/editor/viewer roles)
- Role-based access control with hierarchy
- Soft delete (is_active flag)
- Statistics (episode count, last episode date, duration)
"""

from datetime import UTC
from types import EllipsisType
from typing import Any, cast

import structlog
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.associations import UserPodcast
from app.models.caster import Caster
from app.models.caster_ref import CasterRef
from app.models.episode import Episode
from app.models.podcast import Podcast

logger = structlog.get_logger()


class PodcastService:
    """
    Service for podcast management with multi-user ownership.

    Implements owner/editor/viewer roles via UserPodcast junction table.
    All ownership operations use UserPodcast, not direct podcast.user_id.
    """

    # Valid ISO 639-1 language codes
    VALID_LANGUAGE_CODES = {"en", "es", "fr", "de", "pt", "it", "nl", "pl", "ja", "ko", "zh"}

    # Duration constraints (minutes)
    MIN_DURATION = 5
    MAX_DURATION = 120

    # Role hierarchy for access control
    ROLE_HIERARCHY = {"owner": 3, "editor": 2, "viewer": 1}

    def __init__(self, session: AsyncSession):
        """
        Initialize service with database session.

        Args:
            session: Async SQLAlchemy session
        """
        self.session = session

    async def create_podcast(
        self,
        user_id: int,
        title: str,
        description: str | None = None,
        description_llm: str | None = None,
        language_code: str = "en",
        target_duration_minutes: int = 15,
        topic_focus: str | None = None,
        eligible_host_casters: list[int] | None = None,
        eligible_guest_casters: list[int] | None = None,
    ) -> Podcast:
        """
        Create podcast with user ownership.

        Creates both Podcast record and UserPodcast ownership entry with owner role.

        Args:
            user_id: Owner user ID
            title: Podcast title (required)
            description: Podcast description
            description_llm: Private AI generation instructions (F095)
            language_code: ISO 639-1 language code (default: en)
            target_duration_minutes: Target episode duration (5-120, default: 15)
            topic_focus: Topic focus description
            eligible_host_casters: List of caster IDs for hosts
            eligible_guest_casters: List of caster IDs for guests

        Returns:
            Created Podcast

        Raises:
            ValueError: Invalid parameters or caster IDs
        """
        # Validate language code
        if language_code not in self.VALID_LANGUAGE_CODES:
            logger.warning(
                "invalid_language_code", language_code=language_code, title=title, user_id=user_id
            )
            raise ValueError(
                f"Invalid language code: {language_code}. "
                f"Must be one of {self.VALID_LANGUAGE_CODES}"
            )

        # Validate duration
        if not (self.MIN_DURATION <= target_duration_minutes <= self.MAX_DURATION):
            logger.warning(
                "invalid_duration",
                target_duration_minutes=target_duration_minutes,
                title=title,
                user_id=user_id,
            )
            raise ValueError(
                f"Duration must be between {self.MIN_DURATION} and {self.MAX_DURATION} minutes"
            )

        # Create podcast first (we need the podcast_id to create casters)
        podcast = Podcast(
            user_id=user_id,  # Keep for backward compatibility
            title=title,
            description=description,
            description_llm=description_llm,  # F095: AI generation instructions
            language_code=language_code,
            target_duration_minutes=target_duration_minutes,
            topic_focus=topic_focus,
            eligible_host_casters=[],  # Will be populated after processing refs
            eligible_guest_casters=[],  # Will be populated after processing refs
            is_active=True,
        )

        self.session.add(podcast)
        await self.session.flush()  # Get podcast_id

        # Process caster references: convert caster_ref_ids to caster_ids
        # The input contains caster_ref_ids from the casters_ref table.
        # We create corresponding entries in the casters table for this podcast.
        if eligible_host_casters:
            host_caster_ids = await self._process_caster_refs(
                eligible_host_casters, podcast.podcast_id, "host"
            )
            podcast.eligible_host_casters = host_caster_ids
            logger.info(
                "host_casters_created",
                podcast_id=podcast.podcast_id,
                caster_ref_ids=eligible_host_casters,
                caster_ids=host_caster_ids,
            )

        if eligible_guest_casters:
            guest_caster_ids = await self._process_caster_refs(
                eligible_guest_casters, podcast.podcast_id, "guest"
            )
            podcast.eligible_guest_casters = guest_caster_ids
            logger.info(
                "guest_casters_created",
                podcast_id=podcast.podcast_id,
                caster_ref_ids=eligible_guest_casters,
                caster_ids=guest_caster_ids,
            )

        # Create ownership entry in UserPodcast
        user_podcast = UserPodcast(user_id=user_id, podcast_id=podcast.podcast_id, role="owner")
        self.session.add(user_podcast)

        await self.session.commit()
        await self.session.refresh(podcast)

        logger.info(
            "podcast_created",
            podcast_id=podcast.podcast_id,
            user_id=user_id,
            title=title,
            language=language_code,
            duration=target_duration_minutes,
        )

        return podcast

    async def _process_caster_refs(
        self, caster_ids_or_refs: list[int], podcast_id: int, role: str
    ) -> list[int]:
        """
        Process caster IDs (existing casters or caster references) and create/update
        podcast-specific casters.

        This method handles both cases:
        1. Existing caster_id values from the casters table (when re-saving existing casters)
        2. New caster_ref_id values from the casters_ref table (when selecting new casters)

        The method first checks if an ID corresponds to an existing caster for this podcast.
        If so, it reuses that caster. Otherwise, it treats the ID as a caster_ref_id and
        creates a new caster from the reference template.

        Args:
            caster_ids_or_refs: List of caster IDs (from casters table) or
                               caster reference IDs (from casters_ref table)
            podcast_id: Podcast ID to associate casters with
            role: Caster role (host/guest)

        Returns:
            List of caster_id values from the casters table

        Raises:
            ValueError: If any ID cannot be resolved to a caster or caster reference
        """
        if not caster_ids_or_refs:
            return []

        created_caster_ids = []

        for id_value in caster_ids_or_refs:
            # First, check if this ID is an existing caster_id for this podcast
            existing_by_caster_id = await self.session.execute(
                select(Caster).where(
                    and_(Caster.caster_id == id_value, Caster.podcast_id == podcast_id)
                )
            )
            existing_caster = existing_by_caster_id.scalar_one_or_none()

            if existing_caster:
                # This is an existing caster_id - reuse it
                if existing_caster.role != role:
                    existing_caster.role = role
                existing_caster.is_active = True
                created_caster_ids.append(existing_caster.caster_id)
                logger.debug(
                    "reusing_caster_by_id",
                    caster_id=existing_caster.caster_id,
                    caster_ref_id=existing_caster.caster_ref_id,
                    podcast_id=podcast_id,
                    role=role,
                )
                continue

            # Not an existing caster_id, try to find it as a caster_ref_id
            result = await self.session.execute(
                select(CasterRef).where(
                    and_(CasterRef.caster_ref_id == id_value, CasterRef.is_active)
                )
            )
            caster_ref = result.scalar_one_or_none()

            if not caster_ref:
                logger.warning(
                    "invalid_caster_id_or_ref", id_value=id_value, role=role, podcast_id=podcast_id
                )
                raise ValueError(f"Caster reference {id_value} not found or inactive")

            # Check if a caster already exists for this podcast+caster_ref combination
            existing_by_ref = await self.session.execute(
                select(Caster).where(
                    and_(Caster.podcast_id == podcast_id, Caster.caster_ref_id == id_value)
                )
            )
            existing_caster = existing_by_ref.scalar_one_or_none()

            if existing_caster:
                # Update role if needed and reuse existing caster
                if existing_caster.role != role:
                    existing_caster.role = role
                existing_caster.is_active = True
                created_caster_ids.append(existing_caster.caster_id)
                logger.debug(
                    "reusing_existing_caster",
                    caster_id=existing_caster.caster_id,
                    caster_ref_id=id_value,
                    podcast_id=podcast_id,
                )
            else:
                # Create a new caster from the reference template
                new_caster = Caster(
                    podcast_id=podcast_id,
                    caster_ref_id=id_value,
                    caster_name=caster_ref.caster_name,
                    caster_bio=caster_ref.caster_bio,
                    role=role,
                    personality_traits=caster_ref.personality_traits,
                    expertise_areas=caster_ref.expertise_areas,
                    voice_provider="vibevoice",  # Default provider
                    voice_filename=caster_ref.voice_filename,
                    language_code=caster_ref.language_code,
                    is_active=True,
                )
                self.session.add(new_caster)
                await self.session.flush()  # Get the caster_id
                created_caster_ids.append(new_caster.caster_id)
                logger.info(
                    "caster_created_from_ref",
                    caster_id=new_caster.caster_id,
                    caster_ref_id=id_value,
                    podcast_id=podcast_id,
                    role=role,
                )

        return created_caster_ids

    async def _cleanup_old_casters(
        self, podcast_id: int, new_caster_ids: list[int], role: str
    ) -> None:
        """
        Deactivate old casters that are no longer in the eligible list.

        Args:
            podcast_id: Podcast ID
            new_caster_ids: List of caster IDs to keep
            role: Role to filter (host/guest)
        """
        # Find casters for this podcast with the specified role that are not in the new list
        result = await self.session.execute(
            select(Caster).where(
                and_(
                    Caster.podcast_id == podcast_id,
                    Caster.role == role,
                    Caster.is_active,
                    ~Caster.caster_id.in_(new_caster_ids) if new_caster_ids else True,
                )
            )
        )
        old_casters = result.scalars().all()

        for caster in old_casters:
            caster.is_active = False
            logger.info(
                "caster_deactivated", caster_id=caster.caster_id, podcast_id=podcast_id, role=role
            )

    async def get_podcast(self, podcast_id: int) -> Podcast | None:
        """
        Get podcast by ID with eager-loaded content_areas.

        Args:
            podcast_id: Podcast ID

        Returns:
            Podcast if found, None otherwise (deleted podcasts return None)
        """
        result = await self.session.execute(
            select(Podcast)
            .options(selectinload(Podcast.content_areas))
            .where(Podcast.podcast_id == podcast_id, Podcast.status != "deleted")
        )
        return cast(Podcast | None, result.scalar_one_or_none())

    async def check_user_access(
        self, user_id: int, podcast_id: int, required_role: str = "viewer"
    ) -> bool:
        """
        Check if user has access to podcast with required role.

        Role hierarchy: owner > editor > viewer

        Args:
            user_id: User ID to check
            podcast_id: Podcast ID
            required_role: Required role level (owner, editor, viewer)

        Returns:
            True if user has required access, False otherwise
        """
        result = await self.session.execute(
            select(UserPodcast).where(
                and_(UserPodcast.user_id == user_id, UserPodcast.podcast_id == podcast_id)
            )
        )
        user_podcast = result.scalar_one_or_none()

        if not user_podcast:
            return False

        # Check role hierarchy
        user_level = self.ROLE_HIERARCHY.get(user_podcast.role, 0)
        required_level = self.ROLE_HIERARCHY.get(required_role, 0)

        return user_level >= required_level

    async def get_user_podcast_role(self, user_id: int, podcast_id: int) -> str | None:
        """
        Get user's role for podcast.

        Args:
            user_id: User ID
            podcast_id: Podcast ID

        Returns:
            Role string (owner/editor/viewer) or None if no relationship
        """
        result = await self.session.execute(
            select(UserPodcast.role).where(
                and_(UserPodcast.user_id == user_id, UserPodcast.podcast_id == podcast_id)
            )
        )
        return cast(str | None, result.scalar_one_or_none())

    async def list_podcasts(
        self,
        user_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
        is_active: bool | None = None,
    ) -> dict[str, Any]:
        """
        List podcasts with optional user filtering.

        Args:
            user_id: Filter by user ownership (None for all podcasts)
            page: Page number (1-indexed)
            page_size: Items per page
            is_active: Filter by active status

        Returns:
            {
                "items": [Podcast],
                "total_count": int,
                "page": int,
                "page_size": int
            }
        """
        # Build query - always exclude deleted podcasts
        query = select(Podcast).where(Podcast.status != "deleted")
        filters = []

        # Filter by user ownership via UserPodcast
        if user_id is not None:
            query = query.join(UserPodcast, Podcast.podcast_id == UserPodcast.podcast_id).where(
                UserPodcast.user_id == user_id
            )

        # Filter by active status
        if is_active is not None:
            filters.append(Podcast.is_active == is_active)

        if filters:
            query = query.where(and_(*filters))

        # Get total count - always exclude deleted podcasts
        count_query = select(func.count()).select_from(Podcast).where(Podcast.status != "deleted")
        if user_id is not None:
            count_query = count_query.join(
                UserPodcast, Podcast.podcast_id == UserPodcast.podcast_id
            ).where(UserPodcast.user_id == user_id)
        if filters:
            count_query = count_query.where(and_(*filters))

        total_count_result = await self.session.execute(count_query)
        total_count = total_count_result.scalar()

        # Apply pagination
        offset = (page - 1) * page_size
        query = query.offset(offset).limit(page_size)
        query = query.order_by(Podcast.created_date.desc())

        # Execute query
        result = await self.session.execute(query)
        items = list(result.scalars().all())

        # Add episode statistics for each podcast
        from app.models.episode import Episode

        for podcast in items:
            # Count completed episodes (total)
            stats_query = select(func.count(Episode.episode_id)).where(
                Episode.podcast_id == podcast.podcast_id, Episode.status == "completed"
            )
            completed_result = await self.session.execute(stats_query)
            completed_count = completed_result.scalar() or 0

            # Count public episodes (is_public = true AND status = completed)
            public_query = select(func.count(Episode.episode_id)).where(
                Episode.podcast_id == podcast.podcast_id,
                Episode.status == "completed",
                Episode.is_public,
            )
            public_result = await self.session.execute(public_query)
            public_count = public_result.scalar() or 0

            # Get last completed episode date
            last_episode_query = (
                select(Episode.completed_date)
                .where(Episode.podcast_id == podcast.podcast_id, Episode.status == "completed")
                .order_by(Episode.completed_date.desc())
                .limit(1)
            )
            last_date_result = await self.session.execute(last_episode_query)
            last_date = last_date_result.scalar()

            # Add episode_stats as a dynamic attribute
            podcast.episode_stats = {
                "total": completed_count,
                "published": public_count,  # Count of episodes with is_public=true
                "publicCount": public_count,  # Alias for frontend compatibility
                "draft": 0,
                "generating": 0,
                "last_generated_date": last_date.isoformat() if last_date else None,
            }

        logger.info(
            "podcasts_listed",
            page=page,
            page_size=page_size,
            total_count=total_count,
            user_id=user_id,
            is_active=is_active,
        )

        return {"items": items, "total_count": total_count, "page": page, "page_size": page_size}

    async def update_podcast(
        self,
        podcast_id: int,
        title: str | None = None,
        description: str | None = None,
        description_llm: str | None | EllipsisType = ...,  # Use Ellipsis to distinguish "not provided" from None
        language_code: str | None = None,
        target_duration_minutes: int | float | None = None,
        topic_focus: str | None = None,
        eligible_host_casters: list[int] | None = None,
        eligible_guest_casters: list[int] | None = None,
        episode_frequency: str | None = None,
        publication_schedule: dict | None = None,
        content_area_ids: list[int] | None = None,
        is_active: bool | None = None,
        segment_mix: dict | None = None,
    ) -> Podcast:
        """
        Update podcast with validation (enhanced for F058, F095).

        Args:
            podcast_id: Podcast ID to update
            title: New title
            description: New description
            description_llm: Private AI generation instructions (F095), use None to clear
            language_code: New language code
            target_duration_minutes: New duration
            topic_focus: New topic focus
            eligible_host_casters: New host caster IDs
            eligible_guest_casters: New guest caster IDs
            episode_frequency: New frequency (daily, weekly, manual)
            publication_schedule: New schedule (validated by frequency)
            content_area_ids: New content area IDs (max 5)
            is_active: Enable/disable automatic episode generation

        Returns:
            Updated Podcast

        Raises:
            ValueError: Podcast not found or invalid parameters
        """
        podcast = await self.get_podcast(podcast_id)
        if not podcast:
            logger.warning("podcast_not_found", podcast_id=podcast_id)
            raise ValueError(f"Podcast {podcast_id} not found")

        # Update fields with validation
        if title is not None:
            podcast.title = title

        if description is not None:
            podcast.description = description

        # F095: Update description_llm (allow None to clear the field)
        # Use Ellipsis (...) to distinguish "not provided" from "set to None"
        if description_llm is not ...:
            podcast.description_llm = description_llm

        if language_code is not None:
            if language_code not in self.VALID_LANGUAGE_CODES:
                logger.warning(
                    "invalid_language_code_update",
                    language_code=language_code,
                    podcast_id=podcast_id,
                )
                raise ValueError(
                    f"Invalid language code: {language_code}. "
                    f"Must be one of {self.VALID_LANGUAGE_CODES}"
                )
            podcast.language_code = language_code

        if target_duration_minutes is not None:
            if not (self.MIN_DURATION <= target_duration_minutes <= self.MAX_DURATION):
                logger.warning(
                    "invalid_duration_update",
                    target_duration_minutes=target_duration_minutes,
                    podcast_id=podcast_id,
                )
                raise ValueError(
                    f"Duration must be between {self.MIN_DURATION} and {self.MAX_DURATION} minutes"
                )
            podcast.target_duration_minutes = target_duration_minutes

        if topic_focus is not None:
            podcast.topic_focus = topic_focus

        # Process caster references: convert caster_ref_ids to caster_ids
        # The input eligible_host_casters/eligible_guest_casters contain caster_ref_ids
        # from the casters_ref table. We need to create corresponding entries in the
        # casters table and store those caster_ids.
        if eligible_host_casters is not None:
            # Process caster refs and get actual caster IDs
            host_caster_ids = await self._process_caster_refs(
                eligible_host_casters, podcast_id, "host"
            )
            # Clean up old host casters that are no longer in the list
            await self._cleanup_old_casters(podcast_id, host_caster_ids, "host")
            podcast.eligible_host_casters = host_caster_ids
            logger.info(
                "host_casters_updated",
                podcast_id=podcast_id,
                caster_ref_ids=eligible_host_casters,
                caster_ids=host_caster_ids,
            )

        if eligible_guest_casters is not None:
            # Process caster refs and get actual caster IDs
            guest_caster_ids = await self._process_caster_refs(
                eligible_guest_casters, podcast_id, "guest"
            )
            # Clean up old guest casters that are no longer in the list
            await self._cleanup_old_casters(podcast_id, guest_caster_ids, "guest")
            podcast.eligible_guest_casters = guest_caster_ids
            logger.info(
                "guest_casters_updated",
                podcast_id=podcast_id,
                caster_ref_ids=eligible_guest_casters,
                caster_ids=guest_caster_ids,
            )

        # F058: Validate publication schedule based on frequency
        # Track if schedule changed for EpisodeSchedulingService update
        schedule_changed = False
        normalized_schedule = None

        if episode_frequency is not None:
            if podcast.episode_frequency != episode_frequency:
                schedule_changed = True
            podcast.episode_frequency = episode_frequency

        if publication_schedule is not None:
            # Normalize camelCase keys to snake_case for internal consistency
            # API accepts camelCase (timeOfDay, dayOfWeek) but we store as snake_case
            normalized_schedule = {}
            for key, value in publication_schedule.items():
                if key == "timeOfDay":
                    normalized_schedule["time_of_day"] = value
                elif key == "dayOfWeek":
                    normalized_schedule["day_of_week"] = value
                elif key == "dayOfMonth":
                    normalized_schedule["day_of_month"] = value
                elif key == "days":
                    normalized_schedule["days"] = value
                else:
                    # Keep other keys as-is (already snake_case or unknown)
                    normalized_schedule[key] = value

            # Validate based on current/new frequency
            freq = episode_frequency if episode_frequency is not None else podcast.episode_frequency

            if freq == "daily":
                if "time_of_day" not in normalized_schedule:
                    raise ValueError(
                        "time_of_day field is required for daily schedule (HH:MM format)"
                    )
            elif freq == "weekly":
                if (
                    "day_of_week" not in normalized_schedule
                    or "time_of_day" not in normalized_schedule
                ):
                    raise ValueError(
                        "Weekly schedule requires both 'day_of_week' and 'time_of_day' fields"
                    )
            elif freq == "manual":
                # Manual frequency should have empty schedule
                if normalized_schedule and normalized_schedule != {}:
                    logger.warning(
                        "manual_frequency_with_schedule",
                        podcast_id=podcast_id,
                        schedule=normalized_schedule,
                    )

            # Check if schedule actually changed
            if podcast.publication_schedule != normalized_schedule:
                schedule_changed = True
            podcast.publication_schedule = normalized_schedule

        # F058: Validate content areas (max 5)
        if content_area_ids is not None:
            from app.models.content_area import ContentArea

            if len(content_area_ids) > 5:
                raise ValueError(f"Maximum 5 content areas allowed, got {len(content_area_ids)}")

            # Verify all content areas exist
            if content_area_ids:
                result = await self.session.execute(
                    select(ContentArea).where(ContentArea.content_area_id.in_(content_area_ids))
                )
                found_areas = list(result.scalars().all())
                if len(found_areas) != len(content_area_ids):
                    raise ValueError("One or more content area IDs not found")

                # Update relationship
                podcast.content_areas = found_areas

        # Handle is_active toggle
        if is_active is not None:
            podcast.is_active = is_active
            logger.info("podcast_active_status_changed", podcast_id=podcast_id, is_active=is_active)

        # Handle segment_mix update
        if segment_mix is not None:
            podcast.segment_mix = segment_mix
            logger.info(
                "podcast_segment_mix_updated", podcast_id=podcast_id, segment_mix=segment_mix
            )

        await self.session.commit()

        # Update episode schedules if frequency or schedule changed
        if schedule_changed:
            from app.services.episode_scheduling_service import EpisodeSchedulingService

            scheduling_service = EpisodeSchedulingService(self.session)

            # Build publication_schedule dict for EpisodeSchedulingService
            # The service expects camelCase format: timeOfDay, dayOfWeek, etc.
            schedule_for_service = None
            if podcast.publication_schedule:
                schedule_for_service = {}
                sched = podcast.publication_schedule
                if "time_of_day" in sched:
                    schedule_for_service["timeOfDay"] = sched["time_of_day"]
                if "day_of_week" in sched:
                    schedule_for_service["dayOfWeek"] = sched["day_of_week"]
                if "day_of_month" in sched:
                    schedule_for_service["dayOfMonth"] = sched["day_of_month"]
                if "days" in sched:
                    schedule_for_service["days"] = sched["days"]

            try:
                await scheduling_service.update_episode_schedules(
                    podcast_id=podcast_id,
                    episode_frequency=podcast.episode_frequency,
                    publication_schedule=schedule_for_service,
                    target_duration_minutes=podcast.target_duration_minutes,
                    user_timezone="UTC",  # TODO: Use user's timezone when available
                )
                logger.info(
                    "podcast_schedule_updated",
                    podcast_id=podcast_id,
                    frequency=podcast.episode_frequency,
                    schedule=schedule_for_service,
                )
            except Exception as e:
                # Log error but don't fail the podcast update
                logger.error(
                    "podcast_schedule_update_failed",
                    podcast_id=podcast_id,
                    error=str(e),
                )

        # Re-fetch the podcast to ensure all attributes reflect database values
        # This is important to get database-transformed values (e.g., INTEGER truncation)
        await self.session.refresh(
            podcast, attribute_names=["target_duration_minutes", "content_areas"]
        )

        # Debug: Check if content_areas are loaded after refresh
        logger.debug(
            "update_podcast_refresh",
            podcast_id=podcast_id,
            content_areas_count=len(podcast.content_areas) if podcast.content_areas else 0,
            content_areas_ids=[ca.content_area_id for ca in podcast.content_areas]
            if podcast.content_areas
            else [],
        )

        logger.info("podcast_updated", podcast_id=podcast_id)
        return podcast

    async def delete_podcast(self, podcast_id: int) -> None:
        """
        Soft delete podcast (set is_active=false).

        Args:
            podcast_id: Podcast ID to delete

        Raises:
            ValueError: Podcast not found
        """
        podcast = await self.get_podcast(podcast_id)
        if not podcast:
            logger.warning("podcast_not_found_delete", podcast_id=podcast_id)
            raise ValueError(f"Podcast {podcast_id} not found")

        podcast.is_active = False
        await self.session.flush()  # Ensure changes are written before commit
        await self.session.commit()

        logger.info("podcast_deleted", podcast_id=podcast_id)

    async def add_user_to_podcast(
        self, podcast_id: int, user_id: int, role: str = "viewer"
    ) -> UserPodcast:
        """
        Add user to podcast with role (collaboration).

        Args:
            podcast_id: Podcast ID
            user_id: User ID to add
            role: Role (owner, editor, viewer)

        Returns:
            Created UserPodcast

        Raises:
            ValueError: Invalid role or duplicate entry
        """
        if role not in ("owner", "editor", "viewer"):
            logger.warning("invalid_role", role=role, podcast_id=podcast_id, user_id=user_id)
            raise ValueError(f"Invalid role: {role}. Must be owner, editor, or viewer")

        # Check if already exists
        existing = await self.get_user_podcast_role(user_id, podcast_id)
        if existing:
            logger.warning(
                "user_already_added", user_id=user_id, podcast_id=podcast_id, existing_role=existing
            )
            raise ValueError(
                f"User {user_id} already has role '{existing}' for podcast {podcast_id}"
            )

        user_podcast = UserPodcast(user_id=user_id, podcast_id=podcast_id, role=role)

        self.session.add(user_podcast)
        await self.session.commit()
        await self.session.refresh(user_podcast)

        logger.info("user_added_to_podcast", podcast_id=podcast_id, user_id=user_id, role=role)

        return user_podcast

    async def remove_user_from_podcast(self, podcast_id: int, user_id: int) -> None:
        """
        Remove user from podcast.

        Args:
            podcast_id: Podcast ID
            user_id: User ID to remove

        Raises:
            ValueError: User not associated with podcast or last owner removal
        """
        result = await self.session.execute(
            select(UserPodcast).where(
                and_(UserPodcast.user_id == user_id, UserPodcast.podcast_id == podcast_id)
            )
        )
        user_podcast = result.scalar_one_or_none()

        if not user_podcast:
            logger.warning("user_not_associated", user_id=user_id, podcast_id=podcast_id)
            raise ValueError(f"User {user_id} is not associated with podcast {podcast_id}")

        # Don't allow removing last owner
        if user_podcast.role == "owner":
            owner_count_result = await self.session.execute(
                select(func.count())
                .select_from(UserPodcast)
                .where(and_(UserPodcast.podcast_id == podcast_id, UserPodcast.role == "owner"))
            )
            owner_count = owner_count_result.scalar()

            if owner_count <= 1:
                logger.warning("cannot_remove_last_owner", user_id=user_id, podcast_id=podcast_id)
                raise ValueError(
                    "Cannot remove last owner from podcast. "
                    "Transfer ownership first or delete podcast."
                )

        await self.session.delete(user_podcast)
        await self.session.commit()

        logger.info("user_removed_from_podcast", podcast_id=podcast_id, user_id=user_id)

    async def get_podcast_stats(self, podcast_id: int) -> dict[str, Any]:
        """
        Get podcast statistics.

        Args:
            podcast_id: Podcast ID

        Returns:
            {
                "episode_count": int,
                "last_episode_date": datetime,
                "total_duration_minutes": int
            }
        """
        # Episode count
        episode_count_result = await self.session.execute(
            select(func.count()).select_from(Episode).where(Episode.podcast_id == podcast_id)
        )
        episode_count = episode_count_result.scalar()

        # Last episode date
        last_episode_result = await self.session.execute(
            select(Episode.created_date)
            .where(Episode.podcast_id == podcast_id)
            .order_by(Episode.created_date.desc())
            .limit(1)
        )
        last_episode_date = last_episode_result.scalar_one_or_none()

        # Total duration (sum of all episode durations)
        total_duration_result = await self.session.execute(
            select(func.coalesce(func.sum(Episode.audio_duration_seconds), 0)).where(
                Episode.podcast_id == podcast_id
            )
        )
        total_duration_seconds = total_duration_result.scalar()
        total_duration_minutes = int(total_duration_seconds / 60) if total_duration_seconds else 0

        logger.debug(
            "podcast_stats_retrieved",
            podcast_id=podcast_id,
            episode_count=episode_count,
            total_duration_minutes=total_duration_minutes,
        )

        return {
            "episode_count": episode_count,
            "last_episode_date": last_episode_date,
            "total_duration_minutes": total_duration_minutes,
        }

    # F056: Recent Episodes Module methods

    async def get_podcast_count(self, user_id: int) -> dict[str, Any]:
        """
        Get podcast count for user (for empty state detection).

        Args:
            user_id: User ID to count podcasts for

        Returns:
            {
                "count": int,
                "has_podcasts": bool
            }
        """
        # Count podcasts owned by user (exclude deleted)
        count_result = await self.session.execute(
            select(func.count())
            .select_from(Podcast)
            .where(Podcast.user_id == user_id, Podcast.status != "deleted")
        )
        count = count_result.scalar() or 0

        logger.debug("podcast_count_retrieved", user_id=user_id, count=count)

        return {"count": count, "has_podcasts": count > 0}

    # ========== F058: Enhanced Podcast View API ==========

    async def upload_cover_image(
        self,
        podcast_id: int,
        image_bytes: bytes,
        content_type: str,
        crop_x: int | None = None,
        crop_y: int | None = None,
        crop_width: int | None = None,
        crop_height: int | None = None,
    ) -> None:
        """
        Upload cover image with optional crop (F058).

        Args:
            podcast_id: Podcast ID
            image_bytes: Raw image bytes
            content_type: MIME type (image/jpeg, image/png, image/webp)
            crop_x: X coordinate of crop area
            crop_y: Y coordinate of crop area
            crop_width: Width of crop area
            crop_height: Height of crop area

        Raises:
            ValueError: Podcast not found
            InvalidImageError: Invalid image format or size
        """
        from app.services.cover_image_service import CoverImageService, crop_and_resize

        # Validate podcast exists
        podcast = await self.get_podcast(podcast_id)
        if not podcast:
            raise ValueError(f"Podcast {podcast_id} not found")

        # Validate image
        service = CoverImageService()
        await service.validate_cover_image(image_bytes, content_type)

        # Crop and resize if crop params provided
        if (
            crop_x is not None
            and crop_y is not None
            and crop_width is not None
            and crop_height is not None
        ):
            processed_bytes = crop_and_resize(
                image_bytes,
                crop_x=crop_x,
                crop_y=crop_y,
                crop_width=crop_width,
                crop_height=crop_height,
                target_size=(1200, 1200),
            )
        else:
            # Just resize to 1200x1200
            processed_bytes = crop_and_resize(image_bytes, target_size=(1200, 1200))

        # Store in database and update timestamp for cache busting
        from datetime import datetime

        podcast.cover_image = processed_bytes
        podcast.cover_image_content_type = content_type
        podcast.updated_at = datetime.now(UTC)

        await self.session.commit()

        logger.info(
            "cover_image_uploaded",
            podcast_id=podcast_id,
            content_type=content_type,
            size_bytes=len(processed_bytes),
            cropped=(crop_x is not None),
        )

    async def get_cover_image(self, podcast_id: int) -> tuple[bytes, str]:
        """
        Retrieve cover image binary data (F058).

        Returns the podcast's custom cover image if uploaded,
        otherwise returns the default PodForger logo.

        Args:
            podcast_id: Podcast ID

        Returns:
            Tuple of (image_bytes, content_type)

        Raises:
            ValueError: Podcast not found
        """
        from app.services.cover_image_service import get_default_podcast_logo

        podcast = await self.get_podcast(podcast_id)
        if not podcast:
            raise ValueError(f"Podcast {podcast_id} not found")

        if not podcast.cover_image:
            # Return default logo when no custom cover image
            return get_default_podcast_logo()

        return podcast.cover_image, podcast.cover_image_content_type

    async def get_enhanced_detail(self, podcast_id: int) -> dict[str, Any]:
        """
        Get enhanced podcast detail with eager-loaded relationships (F058).

        Loads podcast with all related data in single query to avoid N+1 problems.

        Args:
            podcast_id: Podcast ID

        Returns:
            {
                "podcast": Podcast,
                "casters": [Caster, ...],
                "content_areas": [ContentArea, ...],
                "stats": {
                    "episode_count": int,
                    "last_episode_date": datetime | None,
                    "total_duration_minutes": int
                }
            }

        Raises:
            ValueError: Podcast not found
        """
        from sqlalchemy.orm import selectinload

        # Load podcast with eager loading (exclude deleted)
        result = await self.session.execute(
            select(Podcast)
            .options(selectinload(Podcast.content_areas))
            .where(Podcast.podcast_id == podcast_id, Podcast.status != "deleted")
        )
        podcast = result.scalar_one_or_none()

        if not podcast:
            raise ValueError(f"Podcast {podcast_id} not found")

        # Load casters (host + guest)
        caster_ids = (podcast.eligible_host_casters or []) + (podcast.eligible_guest_casters or [])
        casters = []
        if caster_ids:
            caster_result = await self.session.execute(
                select(Caster).where(Caster.caster_id.in_(caster_ids))
            )
            casters = list(caster_result.scalars().all())

        # Get stats
        stats = await self.get_podcast_stats(podcast_id)

        logger.debug(
            "enhanced_detail_retrieved",
            podcast_id=podcast_id,
            caster_count=len(casters),
            content_area_count=len(podcast.content_areas),
            episode_count=stats["episode_count"],
        )

        return {
            "podcast": podcast,
            "casters": casters,
            "content_areas": list(podcast.content_areas),
            "stats": stats,
        }
