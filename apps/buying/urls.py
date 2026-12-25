from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.buying import views
from apps.buying.api_views import (
    AuctionViewSet,
    BstockLoginView,
    BstockOrdersView,
    BstockCallsView,
    BstockTokenStatusView,
    BuyingNagsView,
    CategoryGoalView,
    CategoryNeedView,
    DailyBuyingView,
    EstimateProfitView,
    EstimateScoresView,
    LiveLotsView,
    LotDetailView,
    ManifestDropView,
    ManifestPullView,
    MarketplaceViewSet,
    ReportCardsView,
    SweepView,
    WatchlistAuctionViewSet,
    WishlistView,
)

from apps.buying.intake_views import (
    IntakeBidsView,
    IntakeHaveView,
    IntakeLotManifestView,
    IntakeLotsView,
    IntakeOrderApplyView,
    IntakeOrderCreatePoView,
    IntakeOrderManifestView,
    IntakeOrdersView,
    IntakeUploadLearnLayoutView,
    IntakeUploadsView,
)

router = DefaultRouter()
router.register(r'auctions', AuctionViewSet, basename='buying-auction')
router.register(r'watchlist', WatchlistAuctionViewSet, basename='buying-watchlist')
router.register(r'marketplaces', MarketplaceViewSet, basename='buying-marketplace')

urlpatterns = [
    path('token/', views.receive_bstock_token, name='buying_bstock_token'),
    path('bstock_token_status/', BstockTokenStatusView.as_view(), name='buying-bstock-token-status'),
    path('bstock-login/', BstockLoginView.as_view(), name='buying-bstock-login'),
    path('manifest-pulls/', ManifestPullView.as_view(), name='buying-manifest-pulls'),
    path('bstock-orders/', BstockOrdersView.as_view(), name='buying-bstock-orders'),
    # Grok intake (Dash #321): Grok Bot's files, and the page that shows them.
    path('intake/have/', IntakeHaveView.as_view(), name='buying-intake-have'),
    path('intake/uploads/', IntakeUploadsView.as_view(), name='buying-intake-uploads'),
    path('intake/uploads/<int:upload_id>/learn-layout/', IntakeUploadLearnLayoutView.as_view(), name='buying-intake-learn-layout'),
    path('intake/lots/', IntakeLotsView.as_view(), name='buying-intake-lots'),
    path('intake/lots/<str:listing_id>/manifest/', IntakeLotManifestView.as_view(), name='buying-intake-lot-manifest'),
    path('intake/bids/', IntakeBidsView.as_view(), name='buying-intake-bids'),
    path('intake/orders/', IntakeOrdersView.as_view(), name='buying-intake-orders'),
    path('intake/orders/<str:order_number>/manifest/', IntakeOrderManifestView.as_view(), name='buying-intake-order-manifest'),
    path('intake/orders/<str:order_number>/create-po/', IntakeOrderCreatePoView.as_view(), name='buying-intake-order-create-po'),
    path('intake/orders/<str:order_number>/apply/', IntakeOrderApplyView.as_view(), name='buying-intake-order-apply'),
    path('sweep/', SweepView.as_view(), name='buying-sweep'),
    path('wishlist/', WishlistView.as_view(), name='buying-wishlist'),
    path('nags/', BuyingNagsView.as_view(), name='buying-nags'),
    path('estimate-profit/', EstimateProfitView.as_view(), name='buying-estimate-profit'),
    path('estimate-scores/', EstimateScoresView.as_view(), name='buying-estimate-scores'),
    path('live-lots/', LiveLotsView.as_view(), name='buying-live-lots'),
    path('live-lots/<int:pk>/', LotDetailView.as_view(), name='buying-lot-detail'),
    path('manifest-drop/', ManifestDropView.as_view(), name='buying-manifest-drop'),
    path('daily/', DailyBuyingView.as_view(), name='buying-daily'),
    path('bstock-calls/', BstockCallsView.as_view(), name='buying-bstock-calls'),
    path('report-cards/', ReportCardsView.as_view(), name='buying-report-cards'),
    path('category-need/', CategoryNeedView.as_view(), name='buying-category-need'),
    path('category-need/goal/', CategoryGoalView.as_view(), name='buying-category-goal'),
    path('', include(router.urls)),
]
