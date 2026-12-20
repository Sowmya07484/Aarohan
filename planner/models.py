from django.db import models


class Corridor(models.Model):
    name = models.CharField(max_length=200)
    ref = models.CharField(max_length=100)
    source_osm_ids = models.JSONField(default=list)
    utm_epsg = models.IntegerField()
    length_m = models.FloatField()
    centreline_geojson = models.JSONField()
    centreline_utm_coords = models.JSONField()
    osm_cache_file = models.CharField(max_length=300)
    dual_carriageway_note = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"{self.name} ({self.ref}, {self.length_m:.0f} m)"


class RoadSection(models.Model):
    corridor = models.ForeignKey(Corridor, on_delete=models.CASCADE, related_name="sections")
    section_code = models.CharField(max_length=50)
    name = models.CharField(max_length=200)
    start_m = models.FloatField()
    end_m = models.FloatField()
    length_m = models.FloatField()
    section_class = models.CharField(max_length=50)  # pedestrian-exposed | junction-only
    exposure_score = models.FloatField()
    features = models.JSONField(default=dict)
    reference_speed_kmh = models.IntegerField()
    geometry_geojson = models.JSONField()
    priority_score = models.FloatField(default=0.0)
    priority_rank = models.IntegerField(default=0)
    priority_breakdown = models.JSONField(default=dict)
    data_quality_flags = models.JSONField(default=list)

    class Meta:
        ordering = ["priority_rank", "start_m"]

    def __str__(self) -> str:
        return f"{self.section_code}: {self.name} ({self.start_m:.0f}-{self.end_m:.0f} m)"


class SimulatedTrip(models.Model):
    corridor = models.ForeignKey(Corridor, on_delete=models.CASCADE, related_name="trips")
    seed = models.IntegerField()
    direction = models.CharField(max_length=20, default="forward")
    source = models.CharField(max_length=30, default="simulated")
    speed_profile = models.JSONField(default=dict)
    points = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Trip #{self.id} (seed={self.seed}, dir={self.direction}, source={self.source})"


class SectionPassStat(models.Model):
    trip = models.ForeignKey(SimulatedTrip, on_delete=models.CASCADE, related_name="pass_stats")
    section = models.ForeignKey(RoadSection, on_delete=models.CASCADE, related_name="pass_stats")
    direction = models.CharField(max_length=20)
    entry_speed_kmh = models.FloatField()
    mean_speed_kmh = models.FloatField()
    median_speed_kmh = models.FloatField()
    min_speed_kmh = models.FloatField()
    max_speed_kmh = models.FloatField()
    n_observations = models.IntegerField()
    n_passes = models.IntegerField(default=1)
    entry_timestamp = models.CharField(max_length=64)
    source = models.CharField(max_length=30, default="simulated")


class AlertZone(models.Model):
    corridor = models.ForeignKey(Corridor, on_delete=models.CASCADE, related_name="alert_zones")
    section = models.ForeignKey(RoadSection, on_delete=models.CASCADE, related_name="alert_zones")
    direction = models.CharField(max_length=20)
    lead_in_distance_m = models.FloatField()
    lead_in_start_m = models.FloatField()
    lead_in_location_geojson = models.JSONField()
    geofence_polygon_geojson = models.JSONField()
    active_hours = models.CharField(max_length=50)
    message_en = models.TextField()
    message_hi = models.TextField()
    reference_speed_kmh = models.IntegerField()
    priority_score = models.FloatField()
    priority_rank = models.IntegerField()
    repeat_alert_suppression_minutes = models.IntegerField()
    evidence_fields = models.JSONField(default=dict)
    data_quality_flags = models.JSONField(default=list)
    generated_at = models.DateTimeField()
    config_snapshot_hash = models.CharField(max_length=64)

    class Meta:
        ordering = ["priority_rank", "direction"]
