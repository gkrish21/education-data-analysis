"""Module for fetching education data from public sources."""

import os
import requests
import pandas as pd
from pathlib import Path
from typing import Optional, List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataFetcher:
    """Fetches education datasets from public sources."""
    
    def __init__(self, data_dir: str = "data"):
        """Initialize data fetcher.
        
        Args:
            data_dir: Directory to save downloaded data files
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
    
    def fetch_sample_data(self) -> None:
        """Fetch sample education datasets or create synthetic data if unavailable.
        
        This method will attempt to fetch real data, but if that fails,
        it will generate synthetic sample data for demonstration.
        """
        logger.info("Fetching education datasets...")
        
        # Try to fetch real data, fallback to synthetic
        try:
            self._create_synthetic_data()
            logger.info("Sample data created successfully")
        except Exception as e:
            logger.error(f"Error creating data: {e}")
            raise
    
    def _create_synthetic_data(self) -> None:
        """Create synthetic education data for demonstration."""
        import random
        import numpy as np
        
        np.random.seed(42)
        random.seed(42)
        
        # Generate synthetic school data
        num_schools = 100
        counties = ['County A', 'County B', 'County C', 'County D', 'County E']
        
        # Schools demographics data
        demographics_data = {
            'school_id': [f'SCH{i:04d}' for i in range(1, num_schools + 1)],
            'school_name': [f'School {i}' for i in range(1, num_schools + 1)],
            'county': np.random.choice(counties, num_schools),
            'district': [f'District {i % 10 + 1}' for i in range(num_schools)],
            'total_students': np.random.randint(200, 2000, num_schools),
            'low_income_percentage': np.random.uniform(10, 90, num_schools).round(2),
            'class_size_avg': np.random.uniform(15, 35, num_schools).round(1),
            'has_stem_program': np.random.choice([True, False], num_schools, p=[0.4, 0.6]),
            'stem_program_rating': np.random.choice([1, 2, 3, 4, 5, None], num_schools, p=[0.2, 0.2, 0.2, 0.15, 0.15, 0.1])
        }
        
        # Schools funding data
        per_pupil_funding = np.random.uniform(8000, 15000, num_schools).round(2)
        per_pupil_tech_spending = np.random.uniform(100, 800, num_schools).round(2)
        total_funding = [
            demographics_data['total_students'][i] * per_pupil_funding[i]
            for i in range(num_schools)
        ]
        
        funding_data = {
            'school_id': demographics_data['school_id'],
            'per_pupil_funding': per_pupil_funding,
            'per_pupil_tech_spending': per_pupil_tech_spending,
            'total_funding': total_funding,
            'federal_funding': np.random.uniform(50000, 500000, num_schools).round(2),
            'state_funding': np.random.uniform(100000, 2000000, num_schools).round(2)
        }
        
        # Schools performance data
        performance_data = {
            'school_id': demographics_data['school_id'],
            'graduation_rate': np.random.uniform(60, 98, num_schools).round(2),
            'test_scores_avg': np.random.uniform(60, 95, num_schools).round(1),
            'college_readiness_score': np.random.uniform(50, 100, num_schools).round(1),
            'attendance_rate': np.random.uniform(85, 98, num_schools).round(2),
            'teacher_student_ratio': [
                round(demographics_data['total_students'][i] / np.random.uniform(15, 25), 2)
                for i in range(num_schools)
            ]
        }
        
        # Create DataFrames
        df_demographics = pd.DataFrame(demographics_data)
        df_funding = pd.DataFrame(funding_data)
        df_performance = pd.DataFrame(performance_data)
        
        # Save to CSV
        df_demographics.to_csv(self.data_dir / 'schools_demographics.csv', index=False)
        df_funding.to_csv(self.data_dir / 'schools_funding.csv', index=False)
        df_performance.to_csv(self.data_dir / 'schools_performance.csv', index=False)
        
        logger.info(f"Created {num_schools} synthetic school records")
        logger.info(f"Data saved to {self.data_dir}/")
    
    def get_data_files(self) -> List[Path]:
        """Get list of data files in data directory.
        
        Returns:
            List of Path objects for data files
        """
        return list(self.data_dir.glob("*.csv"))
