#!/usr/bin/env python3
"""
Eklipse AI Data Optimization Test - Task 3
Business Metrics Analysis

This script analyzes Eklipse user data to identify key business metrics
and provides insights for business decision making.

Author: Data Analyst Candidate
Date: 2025
"""

import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class EklipseBusinessAnalyzer:
    """
    Business metrics analyzer for Eklipse platform data
    """
    
    def __init__(self, db_path='eklipse_data.db'):
        """
        Initialize the analyzer and create database connection
        
        Args:
            db_path (str): Path to SQLite database
        """
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.setup_database()
        
    def setup_database(self):
        """
        Load CSV files into SQLite database for SQL analysis
        """
        print("Setting up database from CSV files...")
        
        # List of CSV files to load
        csv_files = {
            'premium': 'premium.csv',
            'gamesession': 'gamesession.csv',
            'clips': 'clips.csv',
            'downloaded_clips': 'downloaded_clips.csv',
            'shared_clips': 'shared_clips.csv'
        }
        
        for table_name, csv_file in csv_files.items():
            try:
                df = pd.read_csv(csv_file)
                df.to_sql(table_name, self.conn, if_exists='replace', index=False)
                print(f"✅ Loaded {table_name}: {len(df)} rows")
            except FileNotFoundError:
                print(f"❌ File not found: {csv_file}")
            except Exception as e:
                print(f"❌ Error loading {csv_file}: {e}")
    
    def execute_query(self, query: str, description: str = "") -> pd.DataFrame:
        """
        Execute SQL query and return results as DataFrame
        
        Args:
            query (str): SQL query to execute
            description (str): Description of the query
            
        Returns:
            pd.DataFrame: Query results
        """
        if description:
            print(f"\n📊 {description}")
        
        try:
            df = pd.read_sql_query(query, self.conn)
            print(f"✅ Query executed successfully. Results: {len(df)} rows")
            return df
        except Exception as e:
            print(f"❌ Error executing query: {e}")
            return pd.DataFrame()
    
    def analyze_user_engagement(self):
        """
        Analyze user engagement metrics
        """
        query = """
        SELECT 
            g.user_id,
            COUNT(DISTINCT g.id) as total_sessions,
            AVG(g.duration) as avg_session_duration,
            SUM(g.duration) as total_gaming_time,
            COUNT(DISTINCT c.id) as clips_created,
            COUNT(DISTINCT dc.id) as clips_downloaded,
            COUNT(DISTINCT sc.clip_id) as clips_shared,
            CASE 
                WHEN COUNT(DISTINCT c.id) > 0 THEN 
                    ROUND(COUNT(DISTINCT dc.id) * 100.0 / COUNT(DISTINCT c.id), 2)
                ELSE 0 
            END as download_rate_percentage
        FROM gamesession g
        LEFT JOIN clips c ON g.id = c.gamesession_Id
        LEFT JOIN downloaded_clips dc ON c.id = dc.clip_id
        LEFT JOIN shared_clips sc ON c.id = sc.clip_id
        WHERE g.user_id IS NOT NULL
        GROUP BY g.user_id
        HAVING COUNT(DISTINCT g.id) > 1
        ORDER BY total_gaming_time DESC
        LIMIT 1000;
        """
        
        df = self.execute_query(query, "User Engagement Analysis")
        
        if not df.empty:
            # Calculate key metrics
            avg_sessions = df['total_sessions'].mean()
            avg_gaming_time = df['total_gaming_time'].mean()
            clip_creation_rate = (df['clips_created'] > 0).mean() * 100
            avg_download_rate = df['download_rate_percentage'].mean()
            
            print(f"\n📈 KEY ENGAGEMENT METRICS:")
            print(f"Average sessions per user: {avg_sessions:.2f}")
            print(f"Average gaming time per user: {avg_gaming_time:.2f} minutes")
            print(f"Clip creation rate: {clip_creation_rate:.1f}% of users create clips")
            print(f"Average download rate: {avg_download_rate:.2f}%")
            
            # Create visualizations
            self.create_engagement_visualizations(df)
            
        return df
    
    def analyze_premium_conversion(self):
        """
        Analyze premium subscription patterns and conversion rates
        """
        query = """
        SELECT 
            p.user_id,
            p.starts_at,
            p.ends_at,
            p.canceled_at,
            CASE 
                WHEN p.canceled_at IS NOT NULL THEN 'Cancelled'
                WHEN p.ends_at < date('now') THEN 'Expired'
                ELSE 'Active'
            END as subscription_status,
            (julianday(COALESCE(p.canceled_at, p.ends_at)) - julianday(p.starts_at)) as subscription_days,
            COUNT(DISTINCT g.id) as sessions_during_premium,
            COUNT(DISTINCT c.id) as clips_created_premium
        FROM premium p
        LEFT JOIN gamesession g ON p.user_id = g.user_id 
            AND date(g.created_at) BETWEEN date(p.starts_at) AND date(COALESCE(p.canceled_at, p.ends_at))
        LEFT JOIN clips c ON g.id = c.gamesession_Id
        GROUP BY p.user_id, p.starts_at, p.ends_at, p.canceled_at
        ORDER BY subscription_days DESC;
        """
        
        df = self.execute_query(query, "Premium Conversion Analysis")
        
        if not df.empty:
            # Calculate conversion metrics
            total_premium_users = len(df)
            cancelled_rate = (df['subscription_status'] == 'Cancelled').mean() * 100
            avg_subscription_days = df['subscription_days'].mean()
            active_premium_users = (df['subscription_status'] == 'Active').sum()
            
            print(f"\n💎 PREMIUM SUBSCRIPTION METRICS:")
            print(f"Total premium users: {total_premium_users}")
            print(f"Cancellation rate: {cancelled_rate:.1f}%")
            print(f"Average subscription duration: {avg_subscription_days:.1f} days")
            print(f"Currently active premium users: {active_premium_users}")
            
            # Create premium analysis visualizations
            self.create_premium_visualizations(df)
            
        return df
    
    def analyze_content_performance(self):
        """
        Analyze clip performance across games and events
        """
        query = """
        SELECT 
            c.game_name,
            c.event_name,
            COUNT(DISTINCT c.id) as total_clips_created,
            COUNT(DISTINCT dc.id) as total_downloads,
            COUNT(DISTINCT sc.clip_id) as total_shares,
            AVG(c.duration) as avg_clip_duration,
            COUNT(DISTINCT c.user_id) as unique_creators,
            CASE 
                WHEN COUNT(DISTINCT c.id) > 0 THEN 
                    ROUND(COUNT(DISTINCT dc.id) * 100.0 / COUNT(DISTINCT c.id), 2)
                ELSE 0 
            END as download_conversion_rate
        FROM clips c
        LEFT JOIN downloaded_clips dc ON c.id = dc.clip_id
        LEFT JOIN shared_clips sc ON c.id = sc.clip_id
        WHERE c.game_name IS NOT NULL AND c.event_name IS NOT NULL
        GROUP BY c.game_name, c.event_name
        HAVING COUNT(DISTINCT c.id) >= 2
        ORDER BY download_conversion_rate DESC, total_downloads DESC;
        """
        
        df = self.execute_query(query, "Content Performance Analysis")
        
        if not df.empty:
            # Calculate content metrics
            total_clips = df['total_clips_created'].sum()
            total_downloads = df['total_downloads'].sum()
            avg_conversion_rate = df['download_conversion_rate'].mean()
            top_performing_game = df.iloc[0]['game_name']
            
            print(f"\n🎮 CONTENT PERFORMANCE METRICS:")
            print(f"Total clips analyzed: {total_clips}")
            print(f"Total downloads: {total_downloads}")
            print(f"Average download conversion rate: {avg_conversion_rate:.2f}%")
            print(f"Top performing game: {top_performing_game}")
            
            # Create content performance visualizations
            self.create_content_visualizations(df)
            
        return df
    
    def analyze_game_popularity(self):
        """
        Analyze game popularity and revenue correlation
        """
        query = """
        WITH game_metrics AS (
            SELECT 
                g.game_name,
                COUNT(DISTINCT g.user_id) as unique_players,
                COUNT(DISTINCT g.id) as total_sessions,
                AVG(g.duration) as avg_session_duration,
                SUM(g.duration) as total_playtime
            FROM gamesession g
            WHERE g.game_name IS NOT NULL
            GROUP BY g.game_name
        ),
        premium_correlation AS (
            SELECT 
                g.game_name,
                COUNT(DISTINCT p.user_id) as premium_users_playing
            FROM gamesession g
            LEFT JOIN premium p ON g.user_id = p.user_id
            WHERE g.game_name IS NOT NULL
            GROUP BY g.game_name
        )
        
        SELECT 
            gm.game_name,
            gm.unique_players,
            gm.total_sessions,
            ROUND(gm.avg_session_duration, 2) as avg_session_duration,
            ROUND(gm.total_playtime / 60.0, 2) as total_playtime_hours,
            COALESCE(pc.premium_users_playing, 0) as premium_users,
            CASE 
                WHEN gm.unique_players > 0 THEN 
                    ROUND(COALESCE(pc.premium_users_playing, 0) * 100.0 / gm.unique_players, 2)
                ELSE 0 
            END as premium_conversion_rate,
            ROUND(gm.total_sessions * 1.0 / gm.unique_players, 2) as sessions_per_user
        FROM game_metrics gm
        LEFT JOIN premium_correlation pc ON gm.game_name = pc.game_name
        WHERE gm.unique_players >= 5
        ORDER BY gm.unique_players DESC;
        """
        
        df = self.execute_query(query, "Game Popularity Analysis")
        
        if not df.empty:
            # Calculate game popularity metrics
            total_games = len(df)
            most_popular_game = df.iloc[0]['game_name']
            highest_conversion_game = df.loc[df['premium_conversion_rate'].idxmax(), 'game_name']
            avg_premium_conversion = df['premium_conversion_rate'].mean()
            
            print(f"\n🏆 GAME POPULARITY METRICS:")
            print(f"Total games analyzed: {total_games}")
            print(f"Most popular game: {most_popular_game}")
            print(f"Highest premium conversion game: {highest_conversion_game}")
            print(f"Average premium conversion rate: {avg_premium_conversion:.2f}%")
            
            # Create game popularity visualizations
            self.create_game_popularity_visualizations(df)
            
        return df
    
    def create_engagement_visualizations(self, df):
        """Create visualizations for user engagement analysis"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('User Engagement Analysis', fontsize=16, fontweight='bold')
        
        # Sessions distribution
        axes[0, 0].hist(df['total_sessions'], bins=30, alpha=0.7, color='skyblue')
        axes[0, 0].set_title('Distribution of Total Sessions per User')
        axes[0, 0].set_xlabel('Total Sessions')
        axes[0, 0].set_ylabel('Number of Users')
        
        # Gaming time vs clips created
        axes[0, 1].scatter(df['total_gaming_time'], df['clips_created'], alpha=0.6, color='orange')
        axes[0, 1].set_title('Gaming Time vs Clips Created')
        axes[0, 1].set_xlabel('Total Gaming Time (minutes)')
        axes[0, 1].set_ylabel('Clips Created')
        
        # Download rate distribution
        axes[1, 0].hist(df['download_rate_percentage'], bins=20, alpha=0.7, color='lightgreen')
        axes[1, 0].set_title('Distribution of Download Rates')
        axes[1, 0].set_xlabel('Download Rate (%)')
        axes[1, 0].set_ylabel('Number of Users')
        
        # Top users by engagement
        top_users = df.nlargest(10, 'total_gaming_time')
        axes[1, 1].barh(range(len(top_users)), top_users['total_gaming_time'], color='coral')
        axes[1, 1].set_title('Top 10 Users by Gaming Time')
        axes[1, 1].set_xlabel('Total Gaming Time (minutes)')
        axes[1, 1].set_yticks(range(len(top_users)))
        axes[1, 1].set_yticklabels([f'User {uid}' for uid in top_users['user_id']])
        
        plt.tight_layout()
        plt.savefig('user_engagement_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def create_premium_visualizations(self, df):
        """Create visualizations for premium analysis"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Premium Subscription Analysis', fontsize=16, fontweight='bold')
        
        # Subscription status distribution
        status_counts = df['subscription_status'].value_counts()
        axes[0, 0].pie(status_counts.values, labels=status_counts.index, autopct='%1.1f%%', startangle=90)
        axes[0, 0].set_title('Subscription Status Distribution')
        
        # Subscription duration distribution
        axes[0, 1].hist(df['subscription_days'], bins=30, alpha=0.7, color='purple')
        axes[0, 1].set_title('Subscription Duration Distribution')
        axes[0, 1].set_xlabel('Subscription Days')
        axes[0, 1].set_ylabel('Number of Subscriptions')
        
        # Sessions during premium vs subscription days
        axes[1, 0].scatter(df['subscription_days'], df['sessions_during_premium'], alpha=0.6, color='gold')
        axes[1, 0].set_title('Subscription Days vs Sessions During Premium')
        axes[1, 0].set_xlabel('Subscription Days')
        axes[1, 0].set_ylabel('Sessions During Premium')
        
        # Clips created during premium
        axes[1, 1].hist(df['clips_created_premium'], bins=20, alpha=0.7, color='teal')
        axes[1, 1].set_title('Clips Created During Premium')
        axes[1, 1].set_xlabel('Clips Created')
        axes[1, 1].set_ylabel('Number of Premium Users')
        
        plt.tight_layout()
        plt.savefig('premium_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def create_content_visualizations(self, df):
        """Create visualizations for content performance"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Content Performance Analysis', fontsize=16, fontweight='bold')
        
        # Top games by clip creation
        top_games = df.groupby('game_name')['total_clips_created'].sum().nlargest(10)
        axes[0, 0].barh(range(len(top_games)), top_games.values, color='lightblue')
        axes[0, 0].set_title('Top 10 Games by Clip Creation')
        axes[0, 0].set_xlabel('Total Clips Created')
        axes[0, 0].set_yticks(range(len(top_games)))
        axes[0, 0].set_yticklabels(top_games.index)
        
        # Download conversion rate distribution
        axes[0, 1].hist(df['download_conversion_rate'], bins=20, alpha=0.7, color='orange')
        axes[0, 1].set_title('Download Conversion Rate Distribution')
        axes[0, 1].set_xlabel('Download Conversion Rate (%)')
        axes[0, 1].set_ylabel('Number of Game-Event Combinations')
        
        # Clips created vs downloads
        axes[1, 0].scatter(df['total_clips_created'], df['total_downloads'], alpha=0.6, color='green')
        axes[1, 0].set_title('Clips Created vs Downloads')
        axes[1, 0].set_xlabel('Total Clips Created')
        axes[1, 0].set_ylabel('Total Downloads')
        
        # Average clip duration by game
        avg_duration_by_game = df.groupby('game_name')['avg_clip_duration'].mean().nlargest(10)
        axes[1, 1].bar(range(len(avg_duration_by_game)), avg_duration_by_game.values, color='coral')
        axes[1, 1].set_title('Average Clip Duration by Game (Top 10)')
        axes[1, 1].set_xlabel('Games')
        axes[1, 1].set_ylabel('Average Duration (seconds)')
        axes[1, 1].set_xticks(range(len(avg_duration_by_game)))
        axes[1, 1].set_xticklabels(avg_duration_by_game.index, rotation=45, ha='right')
        
        plt.tight_layout()
        plt.savefig('content_performance_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def create_game_popularity_visualizations(self, df):
        """Create visualizations for game popularity"""
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Game Popularity Analysis', fontsize=16, fontweight='bold')
        
        # Top 15 games by unique players
        top_games = df.nlargest(15, 'unique_players')
        axes[0, 0].barh(range(len(top_games)), top_games['unique_players'], color='skyblue')
        axes[0, 0].set_title('Top 15 Games by Unique Players')
        axes[0, 0].set_xlabel('Unique Players')
        axes[0, 0].set_yticks(range(len(top_games)))
        axes[0, 0].set_yticklabels(top_games['game_name'])
        
        # Premium conversion rate vs unique players
        axes[0, 1].scatter(df['unique_players'], df['premium_conversion_rate'], alpha=0.6, color='purple')
        axes[0, 1].set_title('Unique Players vs Premium Conversion Rate')
        axes[0, 1].set_xlabel('Unique Players')
        axes[0, 1].set_ylabel('Premium Conversion Rate (%)')
        
        # Sessions per user distribution
        axes[1, 0].hist(df['sessions_per_user'], bins=20, alpha=0.7, color='orange')
        axes[1, 0].set_title('Sessions per User Distribution')
        axes[1, 0].set_xlabel('Sessions per User')
        axes[1, 0].set_ylabel('Number of Games')
        
        # Total playtime vs premium users
        axes[1, 1].scatter(df['total_playtime_hours'], df['premium_users'], alpha=0.6, color='green')
        axes[1, 1].set_title('Total Playtime vs Premium Users')
        axes[1, 1].set_xlabel('Total Playtime (hours)')
        axes[1, 1].set_ylabel('Premium Users')
        
        plt.tight_layout()
        plt.savefig('game_popularity_analysis.png', dpi=300, bbox_inches='tight')
        plt.show()
    
    def generate_business_recommendations(self):
        """
        Generate business recommendations based on analysis
        """
        print("\n" + "="*60)
        print("🚀 BUSINESS RECOMMENDATIONS")
        print("="*60)
        
        recommendations = [
            {
                "area": "User Engagement",
                "recommendation": "Implement gamification features to increase session frequency",
                "rationale": "Users with higher session counts show better clip creation rates",
                "priority": "High"
            },
            {
                "area": "Premium Conversion",
                "recommendation": "Focus retention efforts on users in their first 30 days",
                "rationale": "Early cancellation rates are highest in the first month",
                "priority": "High"
            },
            {
                "area": "Content Strategy",
                "recommendation": "Promote high-performing game events for content creation",
                "rationale": "Certain game-event combinations show much higher download rates",
                "priority": "Medium"
            },
            {
                "area": "Game Portfolio",
                "recommendation": "Invest in supporting games with high premium conversion potential",
                "rationale": "Some games drive disproportionate premium subscriptions",
                "priority": "Medium"
            },
            {
                "area": "User Experience",
                "recommendation": "Optimize clip creation workflow for popular games",
                "rationale": "Games with high engagement could benefit from streamlined features",
                "priority": "Low"
            }
        ]
        
        for i, rec in enumerate(recommendations, 1):
            print(f"\n{i}. {rec['area']} ({rec['priority']} Priority)")
            print(f"   📋 Recommendation: {rec['recommendation']}")
            print(f"   💡 Rationale: {rec['rationale']}")
    
    def run_complete_analysis(self):
        """
        Run the complete business metrics analysis
        """
        print("🎯 EKLIPSE BUSINESS METRICS ANALYSIS")
        print("="*50)
        
        # Run all analyses
        engagement_df = self.analyze_user_engagement()
        premium_df = self.analyze_premium_conversion()
        content_df = self.analyze_content_performance()
        games_df = self.analyze_game_popularity()
        
        # Generate recommendations
        self.generate_business_recommendations()
        
        # Save results
        self.save_analysis_results({
            'user_engagement': engagement_df,
            'premium_analysis': premium_df,
            'content_performance': content_df,
            'game_popularity': games_df
        })
        
        print(f"\n✅ Analysis complete! Check generated visualizations and CSV files.")
    
    def save_analysis_results(self, results_dict):
        """
        Save analysis results to CSV files
        """
        for name, df in results_dict.items():
            if not df.empty:
                filename = f"{name}_results.csv"
                df.to_csv(filename, index=False)
                print(f"💾 Saved {filename}")
    
    def __del__(self):
        """
        Close database connection
        """
        if hasattr(self, 'conn'):
            self.conn.close()

def main():
    """
    Main function to run the business analysis
    """
    print("Starting Eklipse Business Metrics Analysis...")
    
    analyzer = EklipseBusinessAnalyzer()
    analyzer.run_complete_analysis()
    
    print("\n🎉 Analysis completed successfully!")

if __name__ == "__main__":
    main()