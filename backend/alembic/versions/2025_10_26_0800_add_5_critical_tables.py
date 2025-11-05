"""Add 5 critical missing tables

Revision ID: a1b2c3d4e5f6
Revises: 962d5e257b03
Create Date: 2025-10-26 08:00:00.000000

Adds:
- user_podcasts: User-podcast ownership junction table
- user_subscriptions: User payment subscriptions
- minute_purchases: A-la-carte minute purchases
- podcast_rss_articles: Podcast-specific article selection tracking
- podcast_config: Podcast-specific configuration overrides
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'a1b2c3d4e5f6'
down_revision = '962d5e257b03'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create user_podcasts table
    op.create_table(
        'user_podcasts',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('podcast_id', sa.Integer(), nullable=False),
        sa.Column('role', sa.String(length=20), server_default='owner', nullable=False),
        sa.Column('created_date', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("role IN ('owner', 'editor', 'viewer')", name='ck_user_podcast_role'),
        sa.ForeignKeyConstraint(['podcast_id'], ['podcasts.podcast_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_user_podcasts')),
        sa.UniqueConstraint('user_id', 'podcast_id', name='uq_user_podcast')
    )

    # Create user_subscriptions table
    op.create_table(
        'user_subscriptions',
        sa.Column('subscription_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('stripe_subscription_id', sa.String(length=255), nullable=True),
        sa.Column('stripe_customer_id', sa.String(length=255), nullable=True),
        sa.Column('plan_name', sa.String(length=50), server_default='free', nullable=False),
        sa.Column('status', sa.String(length=20), server_default='active', nullable=False),
        sa.Column('minute_quota', sa.Integer(), server_default='60', nullable=False),
        sa.Column('minutes_used', sa.Integer(), server_default='0', nullable=False),
        sa.Column('period_start', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('period_end', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('cancel_at_period_end', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('created_date', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_date', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("plan_name IN ('free', 'basic', 'pro', 'enterprise')", name='ck_user_subscription_plan'),
        sa.CheckConstraint("status IN ('active', 'cancelled', 'expired', 'past_due')", name='ck_user_subscription_status'),
        sa.CheckConstraint('minute_quota >= 0', name='ck_user_subscription_quota'),
        sa.CheckConstraint('minutes_used >= 0', name='ck_user_subscription_used'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('subscription_id', name=op.f('pk_user_subscriptions'))
    )
    op.create_index(op.f('ix_user_subscriptions_user_id'), 'user_subscriptions', ['user_id'], unique=True)
    op.create_index('ix_user_subscriptions_stripe_subscription_id', 'user_subscriptions', ['stripe_subscription_id'], unique=True, postgresql_where=sa.text('stripe_subscription_id IS NOT NULL'))
    op.create_index(op.f('ix_user_subscriptions_status'), 'user_subscriptions', ['status'], unique=False)
    op.create_index(op.f('ix_user_subscriptions_period_end'), 'user_subscriptions', ['period_end'], unique=False)

    # Create minute_purchases table
    op.create_table(
        'minute_purchases',
        sa.Column('purchase_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('stripe_payment_intent', sa.String(length=255), nullable=True),
        sa.Column('minutes_purchased', sa.Integer(), nullable=False),
        sa.Column('price_usd', sa.DECIMAL(precision=10, scale=2), nullable=False),
        sa.Column('status', sa.String(length=20), server_default='pending', nullable=False),
        sa.Column('created_date', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("status IN ('pending', 'completed', 'failed', 'refunded')", name='ck_minute_purchase_status'),
        sa.CheckConstraint('minutes_purchased > 0', name='ck_minute_purchase_positive'),
        sa.CheckConstraint('price_usd >= 0', name='ck_minute_purchase_price'),
        sa.ForeignKeyConstraint(['user_id'], ['users.user_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('purchase_id', name=op.f('pk_minute_purchases'))
    )
    op.create_index(op.f('ix_minute_purchases_user_id'), 'minute_purchases', ['user_id'], unique=False)
    op.create_index(op.f('ix_minute_purchases_status'), 'minute_purchases', ['status'], unique=False)
    op.create_index(op.f('ix_minute_purchases_created_date'), 'minute_purchases', ['created_date'], unique=False)

    # Create podcast_rss_articles table
    op.create_table(
        'podcast_rss_articles',
        sa.Column('podcast_article_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('podcast_id', sa.Integer(), nullable=False),
        sa.Column('article_id', sa.Integer(), nullable=False),
        sa.Column('classification_id', sa.Integer(), nullable=True),
        sa.Column('episode_id', sa.Integer(), nullable=True),
        sa.Column('relevance_score', sa.Float(), nullable=True),
        sa.Column('should_include', sa.Boolean(), server_default='false', nullable=False),
        sa.Column('selected_date', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('used_date', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('created_date', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['article_id'], ['rss_articles.article_id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['classification_id'], ['rss_article_classifications.classification_id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['episode_id'], ['episodes.episode_id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['podcast_id'], ['podcasts.podcast_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('podcast_article_id', name=op.f('pk_podcast_rss_articles')),
        sa.UniqueConstraint('podcast_id', 'article_id', name='uq_podcast_article')
    )
    op.create_index(op.f('ix_podcast_rss_articles_podcast_id'), 'podcast_rss_articles', ['podcast_id'], unique=False)
    op.create_index(op.f('ix_podcast_rss_articles_article_id'), 'podcast_rss_articles', ['article_id'], unique=False)
    op.create_index(op.f('ix_podcast_rss_articles_episode_id'), 'podcast_rss_articles', ['episode_id'], unique=False)
    op.create_index('ix_podcast_rss_articles_should_include', 'podcast_rss_articles', ['should_include'], unique=False, postgresql_where=sa.text('should_include = true'))
    op.create_index(op.f('ix_podcast_rss_articles_selected_date'), 'podcast_rss_articles', ['selected_date'], unique=False)

    # Create podcast_config table
    op.create_table(
        'podcast_config',
        sa.Column('config_id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('podcast_id', sa.Integer(), nullable=False),
        sa.Column('config_name', sa.String(length=100), nullable=False),
        sa.Column('config_value', sa.Text(), nullable=False),
        sa.Column('created_date', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_date', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['podcast_id'], ['podcasts.podcast_id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('config_id', name=op.f('pk_podcast_config')),
        sa.UniqueConstraint('podcast_id', 'config_name', name='uq_podcast_config')
    )
    op.create_index(op.f('ix_podcast_config_podcast_id'), 'podcast_config', ['podcast_id'], unique=False)
    op.create_index(op.f('ix_podcast_config_config_name'), 'podcast_config', ['config_name'], unique=False)


def downgrade() -> None:
    # Drop tables in reverse order
    op.drop_index(op.f('ix_podcast_config_config_name'), table_name='podcast_config')
    op.drop_index(op.f('ix_podcast_config_podcast_id'), table_name='podcast_config')
    op.drop_table('podcast_config')

    op.drop_index(op.f('ix_podcast_rss_articles_selected_date'), table_name='podcast_rss_articles')
    op.drop_index('ix_podcast_rss_articles_should_include', table_name='podcast_rss_articles')
    op.drop_index(op.f('ix_podcast_rss_articles_episode_id'), table_name='podcast_rss_articles')
    op.drop_index(op.f('ix_podcast_rss_articles_article_id'), table_name='podcast_rss_articles')
    op.drop_index(op.f('ix_podcast_rss_articles_podcast_id'), table_name='podcast_rss_articles')
    op.drop_table('podcast_rss_articles')

    op.drop_index(op.f('ix_minute_purchases_created_date'), table_name='minute_purchases')
    op.drop_index(op.f('ix_minute_purchases_status'), table_name='minute_purchases')
    op.drop_index(op.f('ix_minute_purchases_user_id'), table_name='minute_purchases')
    op.drop_table('minute_purchases')

    op.drop_index(op.f('ix_user_subscriptions_period_end'), table_name='user_subscriptions')
    op.drop_index(op.f('ix_user_subscriptions_status'), table_name='user_subscriptions')
    op.drop_index('ix_user_subscriptions_stripe_subscription_id', table_name='user_subscriptions')
    op.drop_index(op.f('ix_user_subscriptions_user_id'), table_name='user_subscriptions')
    op.drop_table('user_subscriptions')

    op.drop_table('user_podcasts')
