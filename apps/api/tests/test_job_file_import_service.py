
import json
import unittest

from unittest.mock import patch

from app.agent.jobhunter.services.job_file_import_service import (
    import_job_file,
    parse_required_skills,
    parse_json_jobs,
    parse_csv_jobs,
)


class TestJobFileImportService(unittest.TestCase):

    def test_parse_required_skills(self):
        result = parse_required_skills(
            "Python;FastAPI;LangChain"
        )

        self.assertEqual(
            result,
            ["Python", "FastAPI", "LangChain"],
        )

    def test_parse_json_jobs(self):
        content = json.dumps([
            {
                "company": "测试科技",
                "title": "Python开发工程师",
                "required_skills": ["Python", "FastAPI"],
            }
        ]).encode("utf-8")

        jobs = parse_json_jobs(content)

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["source"], "file_json")

    def test_parse_csv_jobs(self):
        content = (
            "company,title,required_skills\n"
            "测试科技,Python开发工程师,Python;FastAPI\n"
        ).encode("utf-8")

        jobs = parse_csv_jobs(content)

        self.assertEqual(len(jobs), 1)
        self.assertEqual(
            jobs[0]["required_skills"],
            ["Python", "FastAPI"],
        )
        self.assertEqual(jobs[0]["source"], "file_csv")

    def test_reject_invalid_json(self):
        with self.assertRaises(ValueError):
            parse_json_jobs(b"invalid json")

    def test_reject_json_object(self):
        content = json.dumps({
            "company": "测试科技",
            "title": "Python开发工程师",
        }).encode("utf-8")

        with self.assertRaises(ValueError):
            parse_json_jobs(content)

    def test_reject_empty_csv(self):
        with self.assertRaises(ValueError):
            parse_csv_jobs(b"")

    def test_reject_invalid_skill_type(self):
        with self.assertRaises(ValueError):
            parse_required_skills(123)

    @patch(
        "app.agent.jobhunter.services.job_file_import_service.save_jobs"
    )
    def test_import_json_file(self, mock_save_jobs):
        mock_save_jobs.return_value = {
            "total": 1,
            "saved_count": 1,
            "duplicate_count": 0,
            "failed_count": 0,
            "data": [],
        }

        content = json.dumps([
            {
                "company": "测试科技",
                "title": "Python开发工程师",
            }
        ]).encode("utf-8")

        result = import_job_file("jobs.json", content)

        self.assertTrue(result["success"])
        self.assertEqual(result["file_type"], "json")
        self.assertEqual(result["total"], 1)

        mock_save_jobs.assert_called_once()

    def test_reject_invalid_extension(self):
        with self.assertRaises(ValueError):
            import_job_file("jobs.xlsx", b"test")

    def test_reject_oversized_file(self):
        with self.assertRaises(ValueError):
            import_job_file(
                "jobs.json",
                b"x" * (2 * 1024 * 1024 + 1),
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
