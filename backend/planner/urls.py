from django.urls import path

from planner import views

urlpatterns = [
    path("health/", views.health_view, name="health"),
    path("corridors/build/", views.corridors_build_view, name="corridors-build"),
    path("corridors/", views.corridors_list_view, name="corridors-list"),
    path("corridors/<int:corridor_id>/sections/", views.corridor_sections_view, name="corridor-sections"),
    path("trips/simulate/", views.trips_simulate_view, name="trips-simulate"),
    path("trips/<int:trip_id>/passes/", views.trip_passes_view, name="trip-passes"),
    path("trips/<int:trip_id>/replay/", views.trip_replay_view, name="trip-replay"),
    path("zones/", views.zones_list_view, name="zones-list"),
    path("export/zones.geojson", views.export_zones_geojson_view, name="export-zones-geojson"),
    path("export/zones.csv", views.export_zones_csv_view, name="export-zones-csv"),
    path("quality/<int:corridor_id>/", views.quality_report_view, name="quality-report"),
]
