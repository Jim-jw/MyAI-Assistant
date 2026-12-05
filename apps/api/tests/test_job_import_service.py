
import unittest
from unittest.mock import patch

from app.agent.jobhunter.services.job_import_service import (
    validate_job_url,
    import_url_job,
)


class TestJobImportService(unittest.TestCase):

    def test_validate_http_url(self):
        url = "https://www.zhipin.com/job/123"

        self.assertEqual(
            validate_job_url(url),
            url,
        )

    def test_validate_url_with_whitespace(self):
        url = " https://example.com/job/123 "

        self.assertEqual(
            validate_job_url(url),
            "https://example.com/job/123",
        )

    def test_reject_invalid_url(self):
        invalid_urls = [
            "",
            "javascript:alert(1)",
            "file:///etc/passwd",
            "not-a-url",
            "ftp://example.com/job",
        ]

        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    validate_job_url(url)

    @patch(
        "app.agent.jobhunter.services.job_import_service.save_job"
    )
    def test_import_url_job(self, mock_save_job):
        expected = {
            "success": True,
            "saved": True,
            "duplicate": False,
            "job_id": 1,
        }

        mock_save_job.return_value = expected

        job = {
            "company": "测试科技",
            "title": "Python开发工程师",
            "url": "https://example.com/job/123",
        }

        result = import_url_job(job)

        self.assertEqual(result, expected)

        saved_job = mock_save_job.call_args[0][0]

        self.assertEqual(saved_job["source"], "url")
        self.assertEqual(
            saved_job["url"],
            "https://example.com/job/123",
        )

    def test_reject_missing_job_metadata(self):
        with self.assertRaises(ValueError):
            import_url_job({
                "url": "https://example.com/job/123",
            })


if __name__ == "__main__":
    unittest.main(verbosity=2)
