"""
Analytics Engine (Phase 4): tracks token counts and reduction % per
context_snapshots row, and rolls them up into token_analytics for
fast dashboard reads.
"""

from backend.core.base_repo import BaseRepo, now_iso


class AnalyticsEngine(BaseRepo):
    def get_summary(self, project_id: str) -> dict:
        conn = self._connect()
        try:
            row = conn.execute(
                """SELECT COUNT(*) as total_snapshots,
                          AVG(full_memory_token_est) as avg_full,
                          AVG(optimized_token_est) as avg_optimized,
                          AVG(reduction_pct) as avg_reduction,
                          SUM(tokens_saved_est) as total_saved
                   FROM context_snapshots WHERE project_id = ?""",
                (project_id,),
            ).fetchone()
            return {
                "total_snapshots": row["total_snapshots"] or 0,
                "avg_full_tokens": round(row["avg_full"] or 0),
                "avg_optimized_tokens": round(row["avg_optimized"] or 0),
                "avg_reduction_pct": round(row["avg_reduction"] or 0, 1),
                "total_tokens_saved_est": row["total_saved"] or 0,
            }
        finally:
            conn.close()

    def recent_snapshots(self, project_id: str, limit: int = 20):
        conn = self._connect()
        try:
            rows = conn.execute(
                """SELECT id, request_text, provider, full_memory_token_est,
                          optimized_token_est, reduction_pct, created_at
                   FROM context_snapshots WHERE project_id = ?
                   ORDER BY created_at DESC LIMIT ?""",
                (project_id, limit),
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def rollup_period(self, project_id: str, period_start: str, period_end: str) -> dict:
        """Cache a rollup row in token_analytics for a given period."""
        conn = self._connect()
        try:
            row = conn.execute(
                """SELECT COUNT(*) as total_snapshots,
                          AVG(full_memory_token_est) as avg_full,
                          AVG(optimized_token_est) as avg_optimized,
                          AVG(reduction_pct) as avg_reduction,
                          SUM(tokens_saved_est) as total_saved
                   FROM context_snapshots
                   WHERE project_id = ? AND created_at BETWEEN ? AND ?""",
                (project_id, period_start, period_end),
            ).fetchone()
            conn.execute(
                """INSERT INTO token_analytics
                   (project_id, period_start, period_end, total_snapshots,
                    avg_full_tokens, avg_optimized_tokens, avg_reduction_pct, total_tokens_saved_est)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (project_id, period_start, period_end, row["total_snapshots"] or 0,
                 round(row["avg_full"] or 0), round(row["avg_optimized"] or 0),
                 round(row["avg_reduction"] or 0, 1), row["total_saved"] or 0),
            )
            conn.commit()
            return {
                "period_start": period_start, "period_end": period_end,
                "total_snapshots": row["total_snapshots"] or 0,
                "avg_reduction_pct": round(row["avg_reduction"] or 0, 1),
            }
        finally:
            conn.close()
