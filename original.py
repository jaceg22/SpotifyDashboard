import sys
import json
import time
import requests
import base64
import urllib.parse
import webbrowser
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading
import os
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID="4e94cdc6f9c544f8a74b67e5bf31a5bb"  #replace with your Client ID
CLIENT_SECRET="036dc9cdfd0a4bb0a586d9ec606930af"  #replace with your Client Secret
REDIRECT_URI="http://127.0.0.1:8888/callback" #make sure your app Redirect URI is the same as this

auth_code=None
auth_received=False

class CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        global auth_code, auth_received
        
        if self.path.startswith('/callback'):
            query=urllib.parse.urlparse(self.path).query
            params=urllib.parse.parse_qs(query)
            
            if 'code' in params:
                auth_code=params['code'][0]
                auth_received=True
                
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                response_html='''
                <html>
                <body style="text-align: center; font-family: Arial; background: #1db954; color: white; padding: 50px;">
                    <h1>🎵 Authentication Successful!</h1>
                    <p>Your Spotify account has been successfully connected.</p>
                    <p>You can now close this window and return to the terminal.</p>
                </body>
                </html>
                '''
                self.wfile.write(response_html.encode('utf-8'))
            else:
                self.send_response(400)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                self.wfile.write('<h1>Authentication failed</h1>'.encode('utf-8'))
    
    def log_message(self, format, *args):
        pass

class SpotifyAPI:
    def __init__(self):
        self.access_token=None
        self.refresh_token=None
        self.load_saved_token()
        
    def load_saved_token(self):
        """Load saved token from environment variables"""
        try:
            self.access_token=os.getenv('SPOTIFY_ACCESS_TOKEN')
            self.refresh_token=os.getenv('SPOTIFY_REFRESH_TOKEN')
            if self.access_token:
                print("🔐 Found saved authentication token")
        except Exception as e:
            print(f"⚠️  Could not load saved token: {e}")
    
    def save_token(self):
        """Save token to .env file"""
        try:
            env_path='.env'
            env_lines=[]
            
            if os.path.exists(env_path):
                with open(env_path, 'r') as f:
                    env_lines=f.readlines()
            
            env_lines=[line for line in env_lines if not line.startswith('SPOTIFY_ACCESS_TOKEN=') and not line.startswith('SPOTIFY_REFRESH_TOKEN=')]
            
            env_lines.append(f'SPOTIFY_ACCESS_TOKEN={self.access_token}\n')
            if self.refresh_token:
                env_lines.append(f'SPOTIFY_REFRESH_TOKEN={self.refresh_token}\n')
            
            with open(env_path, 'w') as f:
                f.writelines(env_lines)
            
            print("💾 Authentication token saved to .env file")
        except Exception as e:
            print(f"⚠️  Could not save token: {e}")
    
    def get_auth_url(self):
        scopes=[
            'user-read-private', 'user-read-email', 'user-read-playback-state',
            'user-read-currently-playing', 'user-read-recently-played',
            'user-top-read', 'playlist-read-private', 'playlist-read-collaborative'
        ]
        
        params={
            'client_id': CLIENT_ID,
            'response_type': 'code',
            'redirect_uri': REDIRECT_URI,
            'scope': ' '.join(scopes)
        }
        
        return f"https://accounts.spotify.com/authorize?{urllib.parse.urlencode(params)}"
            
    def authenticate(self):
        """Handle the authentication process"""
        global auth_received, auth_code
        
        print("\n🎵 SPOTIFY AUTHENTICATION REQUIRED")
        print("=" * 50)
        print("This is a one-time setup. Your token will be saved for future use.")
        print("🌐 Opening browser for Spotify authentication...")
        
        auth_received=False
        auth_code=None
        
        try:
            server=HTTPServer(('127.0.0.1', 8888), CallbackHandler)
            server_thread=threading.Thread(target=server.serve_forever)
            server_thread.daemon=True
            server_thread.start()
            print("🌐 Started local callback server on port 8888")
        except Exception as e:
            print(f"❌ Could not start callback server: {e}")
            return False
        
        auth_url=self.get_auth_url()
        
        try:
            webbrowser.open_new_tab(auth_url)
            print("🌐 Opened in default browser")
        except:
            print("❌ Could not open browser automatically")
            print(f"📋 Please manually copy and paste this URL into your browser:")
            print(f"   {auth_url}")
        
        print("\n⏳ Waiting for authentication (timeout: 120 seconds)...")
        print("After authorizing, you can return to this terminal.")
        
        #Wait for authentication
        start_time=time.time()
        spinner_chars="⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
        spinner_idx=0
        
        while not auth_received and time.time() - start_time < 120:
            print(f"\r{spinner_chars[spinner_idx]} Waiting for authorization...", end="", flush=True)
            spinner_idx=(spinner_idx + 1) % len(spinner_chars)
            time.sleep(0.1)
        
        print("\r" + " " * 50 + "\r", end="")
        
        server.shutdown()
        
        if auth_received and self.exchange_code_for_token(auth_code):
            print("✅ Authentication successful!")
            self.save_token()
            return True
        else:
            print("❌ Authentication failed or timed out")
            return False
    
    def exchange_code_for_token(self, code):
        auth_header=base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
        
        headers={
            'Authorization': f'Basic {auth_header}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        data={
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': REDIRECT_URI
        }
        
        try:
            response=requests.post("https://accounts.spotify.com/api/token", headers=headers, data=data)
            if response.status_code==200:
                token_data=response.json()
                self.access_token=token_data['access_token']
                self.refresh_token=token_data.get('refresh_token')
                return True
            else:
                print(f"❌ Token exchange failed: {response.status_code}")
                try:
                    error_data=response.json()
                    print(f"   Error: {error_data.get('error', 'Unknown')}")
                    print(f"   Description: {error_data.get('error_description', 'No description')}")
                except:
                    print(f"   Raw response: {response.text}")
        except Exception as e:
            print(f"❌ Token exchange error: {e}")
        return False
    
    def make_request(self, endpoint, params=None):
        if not self.access_token:
            return {"error": "Not authenticated"}
        
        headers={'Authorization': f'Bearer {self.access_token}'}
        url=f"https://api.spotify.com/v1/{endpoint}"
        
        try:
            response=requests.get(url, headers=headers, params=params)
            if response.status_code==401:
                print("🔄 Token expired, please re-authenticate")
                return {"error": "Token expired"}
            return response.json() if response.status_code==200 else {"error": f"Request failed: {response.status_code}"}
        except Exception as e:
            return {"error": str(e)}

def print_header(title):
    """Print a formatted section header"""
    print(f"\n{'=' * 60}")
    print(f"🎵 {title.upper()}")
    print(f"{'=' * 60}")

def analyze_study_music(api):
    """Analyze user's study music habits and provide recommendations"""
    print_header("Your Study Music Analytics")
    
    # More precise study keywords - focus on actual study/work contexts
    study_keywords = ["study", "school", "work", "focus", "concentration", "homework"]
    lofi_keywords = ["lofi", "lo-fi", "lo fi"]
    ambient_keywords = ["ambient", "chill"]
    
    # Study music genres - more specific to instrumental/background music
    study_genres = ["ambient", "instrumental", "downtempo", "new age", "minimalism", "drone"]
    lofi_genres = ["lo-fi", "lofi", "chillhop", "jazz fusion"]
    
    # Initialize counters
    study_playlists = []
    lofi_playlists = []
    ambient_playlists = []
    study_tracks = []
    total_study_time = 0
    genre_stats = {"lo-fi": 0, "ambient": 0, "instrumental": 0, "downtempo": 0}
    
    # Analyze user's playlists
    print("🔍 Analyzing your playlists...")
    playlists_data = api.make_request("me/playlists", {"limit": 50})
    
    if 'items' in playlists_data:
        for playlist in playlists_data['items']:
            playlist_name = playlist['name'].lower()
            
            # Check for study/work/school playlists
            if any(keyword in playlist_name for keyword in study_keywords):
                study_playlists.append(playlist)
            # Check for lofi playlists
            elif any(keyword in playlist_name for keyword in lofi_keywords):
                lofi_playlists.append(playlist)
            # Check for ambient/chill playlists
            elif any(keyword in playlist_name for keyword in ambient_keywords):
                ambient_playlists.append(playlist)
            
            # Calculate duration for any study-related playlist
            if (any(keyword in playlist_name for keyword in study_keywords + lofi_keywords + ambient_keywords)):
                tracks_data = api.make_request(f"playlists/{playlist['id']}/tracks", {"limit": 100})
                if 'items' in tracks_data:
                    playlist_duration = 0
                    for item in tracks_data['items']:
                        if item and item.get('track') and item['track'] and item['track'].get('duration_ms'):
                            playlist_duration += item['track']['duration_ms']
                    total_study_time += playlist_duration
    
    # Analyze top tracks for study-related content - be more selective
    print("🔍 Analyzing your top tracks...")
    for time_range in ["short_term", "medium_term", "long_term"]:
        top_tracks = api.make_request("me/top/tracks", {"time_range": time_range, "limit": 50})
        if 'items' in top_tracks:
            for track in top_tracks['items']:
                # Only check artist genres for instrumental/ambient music
                is_study_track = False
                
                # Check if track is likely instrumental/ambient based on artist genres
                for artist in track['artists']:
                    artist_data = api.make_request(f"artists/{artist['id']}")
                    if 'genres' in artist_data:
                        for genre in artist_data['genres']:
                            genre_lower = genre.lower()
                            
                            # Check for lo-fi genres
                            if any(lofi_term in genre_lower for lofi_term in ["lo-fi", "lofi", "chillhop", "jazz fusion"]):
                                genre_stats["lo-fi"] += track['duration_ms']
                                is_study_track = True
                            
                            # Check for ambient/instrumental genres
                            elif any(ambient_term in genre_lower for ambient_term in ["ambient", "instrumental", "downtempo", "new age", "minimalism", "drone"]):
                                if "ambient" in genre_lower:
                                    genre_stats["ambient"] += track['duration_ms']
                                elif "instrumental" in genre_lower:
                                    genre_stats["instrumental"] += track['duration_ms']
                                elif "downtempo" in genre_lower:
                                    genre_stats["downtempo"] += track['duration_ms']
                                is_study_track = True
                
                # Only add tracks that are actually study music based on genres
                if is_study_track:
                    study_tracks.append(track)
    
    # Search for public study playlists - more targeted searches
    print("🔍 Finding popular study playlists...")
    public_study_playlists = []
    search_terms = [
        "lofi hip hop study", 
        "ambient study music", 
        "instrumental focus music",
        "lofi radio",
        "study beats",
        "work music instrumental"
    ]
    
    for keyword in search_terms:
        search_results = api.make_request("search", {
            "q": keyword,
            "type": "playlist",
            "limit": 5
        })
        if 'playlists' in search_results and 'items' in search_results['playlists']:
            for playlist in search_results['playlists']['items']:
                if playlist:  # Check if playlist is not None
                    public_study_playlists.append(playlist)
    
    # Display results
    print_header("Study Music Statistics")
    
    # Convert total study time to readable format
    total_hours = total_study_time // (1000 * 60 * 60)
    total_minutes = (total_study_time % (1000 * 60 * 60)) // (1000 * 60)
    
    # Combine all study-related playlists
    all_study_playlists = study_playlists + lofi_playlists + ambient_playlists
    
    print(f"📊 Total Study Playlist Time: {total_hours}h {total_minutes}m")
    print(f"📚 Study/Work/School Playlists: {len(study_playlists)}")
    print(f"🎵 Lo-Fi Playlists: {len(lofi_playlists)}")
    print(f"🌊 Ambient/Chill Playlists: {len(ambient_playlists)}")
    print(f"🎧 Instrumental Tracks in Top Songs: {len(study_tracks)}")
    
    # Show study playlists by category
    if study_playlists:
        print_header("Your Study/Work/School Playlists")
        for i, playlist in enumerate(study_playlists[:5], 1):
            track_count = playlist.get('tracks', {}).get('total', 'N/A')
            print(f"{i:2d}. {playlist['name']}")
            print(f"    🎵 Tracks: {track_count}")
            print(f"    👤 Owner: {playlist.get('owner', {}).get('display_name', 'N/A')}")
    
    if lofi_playlists:
        print_header("Your Lo-Fi Playlists")
        for i, playlist in enumerate(lofi_playlists[:5], 1):
            track_count = playlist.get('tracks', {}).get('total', 'N/A')
            print(f"{i:2d}. {playlist['name']}")
            print(f"    🎵 Tracks: {track_count}")
            print(f"    👤 Owner: {playlist.get('owner', {}).get('display_name', 'N/A')}")
    
    if ambient_playlists:
        print_header("Your Ambient/Chill Playlists")
        for i, playlist in enumerate(ambient_playlists[:5], 1):
            track_count = playlist.get('tracks', {}).get('total', 'N/A')
            print(f"{i:2d}. {playlist['name']}")
            print(f"    🎵 Tracks: {track_count}")
            print(f"    👤 Owner: {playlist.get('owner', {}).get('display_name', 'N/A')}")
    
    # Genre listening time analysis - only show genres with actual listening time
    print_header("Study Genre Listening Time")
    has_genre_data = False
    for genre, duration in genre_stats.items():
        if duration > 0:
            hours = duration // (1000 * 60 * 60)
            minutes = (duration % (1000 * 60 * 60)) // (1000 * 60)
            print(f"🎭 {genre.title()}: {hours}h {minutes}m")
            has_genre_data = True
    
    if not has_genre_data:
        print("📊 No specific study genre listening data found in your top tracks")
        print("💡 Listen to more lo-fi, ambient, or instrumental music to see detailed stats!")
    
    if study_tracks:
        print_header("Your Instrumental/Study Tracks in Top Songs")
        for i, track in enumerate(study_tracks[:10], 1):
            artists = ", ".join([artist['name'] for artist in track['artists']])
            print(f"{i:2d}. {track['name']} - {artists}")
            print(f"    📈 Popularity: {track['popularity']}/100")
    
    # Generate recommendations - focus on instrumental/ambient music
    print_header("Personalized Study Music Recommendations")
    
    # Get recommendations based on study tracks if available
    if study_tracks:
        # Use top study tracks as seed
        seed_tracks = [track['id'] for track in study_tracks[:5]]
        recommendations = api.make_request("recommendations", {
            "seed_tracks": ",".join(seed_tracks),
            "limit": 8,
            "target_energy": 0.2,  # Very low energy for studying
            "target_valence": 0.4,  # Slightly melancholic/neutral mood
            "target_danceability": 0.3,  # Low danceability
            "target_speechiness": 0.1  # Minimal vocals/speech
        })
        
        if 'tracks' in recommendations:
            print("🎯 Based on your instrumental listening habits:")
            for i, track in enumerate(recommendations['tracks'], 1):
                artists = ", ".join([artist['name'] for artist in track['artists']])
                print(f"{i:2d}. {track['name']} - {artists}")
                print(f"    💿 Album: {track['album']['name']}")
    else:
        print("💡 No instrumental tracks found in your listening history yet.")
        print("🎵 Here are some popular study music recommendations:")
    
    # Search for high-quality study music - more specific searches
    print("\n🔥 Popular Study Music You Might Like:")
    study_searches = [
        "lofi hip hop instrumental", 
        "ambient instrumental study",
        "piano instrumental focus",
        "chillhop instrumental"
    ]
    
    for search_term in study_searches[:2]:
        search_results = api.make_request("search", {
            "q": search_term,
            "type": "track",
            "limit": 3
        })
        
        if 'tracks' in search_results and 'items' in search_results['tracks']:
            print(f"\n📚 {search_term.title()}:")
            for i, track in enumerate(search_results['tracks']['items'], 1):
                if track:  # Check if track is not None
                    artists = ", ".join([artist['name'] for artist in track['artists']])
                    print(f"  {i}. {track['name']} - {artists}")
    
    # Show popular study playlists - filter for quality
    if public_study_playlists:
        print_header("Popular Study Playlists to Explore")
        seen_playlists = set()
        count = 0
        for playlist in public_study_playlists:
            if (playlist and 
                playlist.get('id') not in seen_playlists and 
                count < 6 and
                playlist.get('tracks', {}).get('total', 0) > 20):  # Only playlists with decent track count
                
                seen_playlists.add(playlist['id'])
                count += 1
                track_count = playlist.get('tracks', {}).get('total', 'N/A')
                description = playlist.get('description', 'No description')
                if description and len(description) > 100:
                    description = description[:100] + "..."
                
                print(f"{count}. {playlist['name']}")
                print(f"   🎵 Tracks: {track_count}")
                print(f"   👤 By: {playlist.get('owner', {}).get('display_name', 'N/A')}")
                if description and description != 'No description':
                    print(f"   📝 Description: {description}")
    
    # Spotify Radio recommendations
    print_header("Spotify Radio Stations for Studying")
    radio_searches = ["lofi radio", "ambient radio", "study radio", "chillhop radio"]
    
    for radio_term in radio_searches[:2]:
        search_results = api.make_request("search", {
            "q": radio_term,
            "type": "playlist",
            "limit": 2
        })
        
        if 'playlists' in search_results and 'items' in search_results['playlists']:
            print(f"\n📻 {radio_term.title()}:")
            for i, playlist in enumerate(search_results['playlists']['items'], 1):
                if playlist and 'radio' in playlist['name'].lower():
                    track_count = playlist.get('tracks', {}).get('total', 'N/A')
                    print(f"  {i}. {playlist['name']}")
                    print(f"     🎵 Tracks: {track_count}")
                    break  # Only show one radio station per category

def show_user_data(api):
    """Display all user data"""
    print_header("Your Spotify Data")
    
    #Profile
    profile_data=api.make_request("me")
    if "error" not in profile_data:
        name=profile_data.get('display_name', 'N/A')
        email=profile_data.get('email', 'N/A')
        country=profile_data.get('country', 'N/A')
        followers=profile_data.get('followers', {}).get('total', 0)
        subscription=profile_data.get('product', 'N/A')
        user_id=profile_data.get('id', 'N/A')
        
        if not name or name=='N/A' or name=='':
            print("❌ Could not load profile data - this might be a new account or there was an error")
            print("💡 Try listening to some music first, then check back later")
            return
        
        print(f"👤 Display Name: {name}")
        print(f"🆔 User ID: {user_id}")
        print(f"📧 Email: {email}")
        print(f"🌍 Country: {country}")
        print(f"👥 Followers: {followers:,}")
        print(f"💳 Subscription Type: {subscription}")
    else:
        print("❌ Could not load profile data")
        return
    
    #Currently Playing
    print_header("Currently Playing")
    current_data=api.make_request("me/player/currently-playing")
    
    if current_data and 'item' in current_data and 'error' not in current_data:
        track=current_data['item']
        artists=", ".join([artist['name'] for artist in track['artists']])
        
        progress_ms=current_data.get('progress_ms', 0)
        duration_ms=track['duration_ms']
        prog_min, prog_sec=divmod(progress_ms // 1000, 60)
        dur_min, dur_sec=divmod(duration_ms // 1000, 60)
        
        print(f"🎶 Track: {track['name']}")
        print(f"👨‍🎤 Artist(s): {artists}")
        print(f"💿 Album: {track['album']['name']}")
        print(f"🔥 Popularity: {track['popularity']}/100")
        print(f"🔀 Shuffle: {current_data.get('shuffle_state', 'N/A')}")
        print(f"🔁 Repeat: {current_data.get('repeat_state', 'N/A')}")
        print(f"▶️ Is Playing: {current_data.get('is_playing', 'N/A')}")
        
        progress_percent=(progress_ms / duration_ms) * 100
        bar_length=30
        filled_length=int(bar_length * progress_percent / 100)
        bar='█' * filled_length + '░' * (bar_length - filled_length)
        print(f"Progress: [{bar}] {progress_percent:.1f}%")
        print(f"⏱️  Progress: {prog_min}:{prog_sec:02d} / {dur_min}:{dur_sec:02d}")
    else:
        print("🎵 No music currently playing")
    
    #Top Tracks
    print_header("Your Top Tracks (Last 4 Weeks)")
    top_tracks=api.make_request("me/top/tracks", {"time_range": "short_term", "limit": 10})
    
    if 'items' in top_tracks and top_tracks['items']:
        for i, track in enumerate(top_tracks['items'], 1):
            artists=", ".join([artist['name'] for artist in track['artists']])
            print(f"{i:2d}. {track['name']} - {artists}")
            print(f"    💿 Album: {track['album']['name']}")
            print(f"    📈 Popularity: {track['popularity']}/100")
    else:
        print("❌ No top tracks found - listen to more music to build your listening history!")
    
    #Top Artists
    print_header("Your Top Artists (Last 4 Weeks)")
    top_artists=api.make_request("me/top/artists", {"time_range": "short_term", "limit": 10})
    
    if 'items' in top_artists and top_artists['items']:
        for i, artist in enumerate(top_artists['items'], 1):
            genres=", ".join(artist.get('genres', [])) or "No genres listed"
            print(f"{i:2d}. {artist['name']}")
            print(f"    🎭 Genres: {genres}")
            print(f"    📈 Popularity: {artist['popularity']}/100")
            print(f"    👥 Followers: {artist['followers']['total']:,}")
    else:
        print("❌ No top artists found - listen to more music to build your listening history!")
    
    #Playlists
    print_header("Your Playlists")
    playlists_data=api.make_request("me/playlists", {"limit": 10})
    
    if 'items' in playlists_data and playlists_data['items']:
        print(f"📚 Total playlists: {playlists_data.get('total', 'N/A')}")
        print()
        for i, playlist in enumerate(playlists_data['items'], 1):
            print(f"{i:2d}. {playlist['name']}")
            print(f"    🎵 Tracks: {playlist.get('tracks', {}).get('total', 'N/A')}")
            print(f"    🔓 Public: {playlist.get('public', 'N/A')}")
            print(f"    👤 Owner: {playlist.get('owner', {}).get('display_name', 'N/A')}")
    else:
        print("❌ No playlists found - create some playlists to see them here!")

def get_popular_artists_by_genre(api, market=None, limit=10):
    """Get popular artists by searching popular genres"""
    try:
        popular_genres=["pop", "hip-hop", "rock", "electronic", "country", "r&b"]
        all_artists=[]
        
        for genre in popular_genres[:3]:
            search_params={
                "q": f"genre:{genre}",
                "type": "artist",
                "limit": 5
            }
            if market:
                search_params["market"]=market
                
            search_results=api.make_request("search", search_params)
            
            if 'artists' in search_results and 'items' in search_results['artists']:
                for artist in search_results['artists']['items']:
                    if artist and artist.get('name') and artist.get('popularity', 0) > 50:
                        all_artists.append(artist)
        
        seen_ids=set()
        unique_artists=[]
        for artist in all_artists:
            if artist['id'] not in seen_ids:
                seen_ids.add(artist['id'])
                unique_artists.append(artist)
        
        unique_artists.sort(key=lambda x: (x.get('popularity', 0), x.get('followers', {}).get('total', 0)), reverse=True)
        
        for i, artist in enumerate(unique_artists[:limit], 1):
            genres=", ".join(artist.get('genres', [])) or "No genres listed"
            print(f"{i:2d}. {artist['name']}")
            print(f"    🎭 Genres: {genres}")
            print(f"    📈 Popularity: {artist.get('popularity', 0)}/100")
            print(f"    👥 Followers: {artist.get('followers', {}).get('total', 0):,}")
        
        return len(unique_artists) > 0
        
    except Exception as e:
        return False

def show_us_charts(api):
    """Show top charts in US"""
    print_header("Top Charts in United States")
    
    print_header("New Albums in US")
    try:
        new_releases=api.make_request("browse/new-releases", {"country": "US", "limit": 10})
        
        if 'albums' in new_releases and 'items' in new_releases['albums']:
            for i, album in enumerate(new_releases['albums']['items'], 1):
                if album and album.get('name') and album.get('artists'):
                    artists=", ".join([artist.get('name', 'Unknown') for artist in album.get('artists', [])])
                    print(f"{i:2d}. {album['name']} - {artists}")
                    print(f"    📅 Release Date: {album.get('release_date', 'Unknown')}")
                    print(f"    🎵 Total Tracks: {album.get('total_tracks', 'N/A')}")
        else:
            print("❌ No new releases data available")
    except Exception as e:
        print(f"❌ Error loading new releases: {str(e)}")
    
    print_header("Popular Artists in US")
    if not get_popular_artists_by_genre(api, "US", 10):
        print("❌ No popular artists data available")

def show_global_charts(api):
    """Show global top charts"""
    print_header("Global Charts")
    
    print_header("New Albums Globally")
    try:
        new_releases=api.make_request("browse/new-releases", {"limit": 10})
        
        if 'albums' in new_releases and 'items' in new_releases['albums']:
            for i, album in enumerate(new_releases['albums']['items'], 1):
                if album and album.get('name') and album.get('artists'):
                    artists=", ".join([artist.get('name', 'Unknown') for artist in album.get('artists', [])])
                    print(f"{i:2d}. {album['name']} - {artists}")
                    print(f"    📅 Release Date: {album.get('release_date', 'Unknown')}")
                    print(f"    🎵 Total Tracks: {album.get('total_tracks', 'N/A')}")
        else:
            print("❌ No global new releases data available")
    except Exception as e:
        print(f"❌ Error loading new releases: {str(e)}")
    
    print_header("Popular Artists Globally")
    if not get_popular_artists_by_genre(api, None, 10):
        print("❌ No popular artists data available")

def search_artist(api):
    """Search for an artist and display their data"""
    print_header("Artist Search")
    
    artist_name=input("🔍 Enter artist name to search: ").strip()
    if not artist_name:
        print("❌ No artist name provided")
        return
    
    search_results=api.make_request("search", {
        "q": artist_name,
        "type": "artist",
        "limit": 5
    })
    
    if 'artists' in search_results and search_results['artists']['items']:
        artists=search_results['artists']['items']
        print(f"\n🎤 Found {len(artists)} artist(s):")
        
        for i, artist in enumerate(artists, 1):
            print(f"{i}. {artist['name']} ({artist['followers']['total']:,} followers)")
        
        try:
            choice=int(input(f"\nSelect artist (1-{len(artists)}): ")) - 1
            if 0 <= choice < len(artists):
                selected_artist=artists[choice]
                display_artist_details(api, selected_artist)
            else:
                print("❌ Invalid selection")
        except ValueError:
            print("❌ Invalid input")
    else:
        print(f"❌ No artists found for '{artist_name}'")

def search_song(api):
    """Search for a song and display its data"""
    print_header("Song Search")
    
    song_name=input("🔍 Enter song name to search: ").strip()
    if not song_name:
        print("❌ No song name provided")
        return
    
    search_results=api.make_request("search", {
        "q": song_name,
        "type": "track",
        "limit": 5
    })
    
    if 'tracks' in search_results and search_results['tracks']['items']:
        tracks=search_results['tracks']['items']
        print(f"\n🎵 Found {len(tracks)} song(s):")
        
        for i, track in enumerate(tracks, 1):
            artists=", ".join([artist['name'] for artist in track['artists']])
            album_name=track['album']['name']
            explicit_marker=" 🅴" if track.get('explicit', False) else ""
            print(f"{i}. {track['name']}{explicit_marker} - {artists}")
            print(f"   💿 Album: {album_name}")
        
        try:
            choice=int(input(f"\nSelect song (1-{len(tracks)}): ")) - 1
            if 0 <= choice < len(tracks):
                selected_track=tracks[choice]
                display_song_details(api, selected_track)
            else:
                print("❌ Invalid selection")
        except ValueError:
            print("❌ Invalid input")
    else:
        print(f"❌ No songs found for '{song_name}'")

def search_album(api):
    """Search for an album and display its data"""
    print_header("Album Search")
    
    album_name=input("🔍 Enter album name to search: ").strip()
    if not album_name:
        print("❌ No album name provided")
        return
    
    search_results=api.make_request("search", {
        "q": album_name,
        "type": "album",
        "limit": 5
    })
    
    if 'albums' in search_results and search_results['albums']['items']:
        albums=search_results['albums']['items']
        print(f"\n💿 Found {len(albums)} album(s):")
        
        for i, album in enumerate(albums, 1):
            artists=", ".join([artist['name'] for artist in album['artists']])
            print(f"{i}. {album['name']} - {artists} ({album.get('release_date', 'Unknown')})")
        
        try:
            choice=int(input(f"\nSelect album (1-{len(albums)}): ")) - 1
            if 0 <= choice < len(albums):
                selected_album=albums[choice]
                display_album_details(api, selected_album)
            else:
                print("❌ Invalid selection")
        except ValueError:
            print("❌ Invalid input")
    else:
        print(f"❌ No albums found for '{album_name}'")

def display_song_details(api, track):
    """Display detailed information about a song"""
    print_header(f"Song: {track['name']}")
    
    artists=", ".join([artist['name'] for artist in track['artists']])
    duration_min, duration_sec=divmod(track['duration_ms'] // 1000, 60)
    
    print(f"🎵 Name: {track['name']}")
    print(f"👨‍🎤 Artist(s): {artists}")
    print(f"💿 Album: {track['album']['name']}")
    print(f"📈 Popularity: {track['popularity']}/100")
    print(f"📅 Release Date: {track['album'].get('release_date', 'Unknown')}")
    print(f"⏱️  Duration: {duration_min}:{duration_sec:02d}")
    print(f"🎵 Track ID: {track['id']}")

def display_artist_details(api, artist):
    """Display detailed information about an artist"""
    print_header(f"Artist: {artist['name']}")
    
    genres=", ".join(artist.get('genres', [])) or "No genres listed"
    print(f"🎤 Name: {artist['name']}")
    print(f"🎭 Genres: {genres}")
    print(f"📈 Popularity: {artist['popularity']}/100")
    print(f"👥 Followers: {artist['followers']['total']:,}")
    print(f"🎵 Artist ID: {artist['id']}")
    
    print_header(f"Top Tracks by {artist['name']}")
    top_tracks=api.make_request(f"artists/{artist['id']}/top-tracks", {"market": "US"})
    
    if 'tracks' in top_tracks:
        for i, track in enumerate(top_tracks['tracks'][:10], 1):
            print(f"{i:2d}. {track['name']}")
            print(f"    💿 Album: {track['album']['name']}")
            print(f"    📈 Popularity: {track['popularity']}/100")
            print(f"    ⏱️  Duration: {track['duration_ms'] // 1000 // 60}:{(track['duration_ms'] // 1000) % 60:02d}")
    
    print_header(f"Albums by {artist['name']}")
    albums=api.make_request(f"artists/{artist['id']}/albums", {
        "include_groups": "album,single",
        "market": "US",
        "limit": 10
    })
    
    if 'items' in albums:
        for i, album in enumerate(albums['items'], 1):
            release_date=album.get('release_date', 'Unknown')
            print(f"{i:2d}. {album['name']} ({release_date})")
            print(f"    🎵 Total Tracks: {album.get('total_tracks', 'N/A')}")

def display_album_details(api, album):
    """Display detailed information about an album"""
    print_header(f"Album: {album['name']}")
    
    artists=", ".join([artist['name'] for artist in album['artists']])
    
    print(f"💿 Name: {album['name']}")
    print(f"👨‍🎤 Artist(s): {artists}")
    print(f"📈 Popularity: {album.get('popularity', 'N/A')}/100")
    print(f"🎵 Total Tracks: {album.get('total_tracks', 'N/A')}")
    print(f"📅 Release Date: {album.get('release_date', 'Unknown')}")
    print(f"🏷️  Album Type: {album.get('album_type', 'Unknown')}")
    print(f"💿 Album ID: {album['id']}")
    
    #Get album genres from artists
    if album['artists']:
        main_artist_id=album['artists'][0]['id']
        artist_data=api.make_request(f"artists/{main_artist_id}")
        if 'error' not in artist_data and artist_data.get('genres'):
            genres=", ".join(artist_data['genres']) or "No genres listed"
            print(f"🎭 Genres: {genres}")
        else:
            print(f"🎭 Genres: No genres listed")
    
    #Get album tracks
    print_header(f"Tracks in {album['name']}")
    tracks=api.make_request(f"albums/{album['id']}/tracks", {"limit": 20})
    
    if 'items' in tracks:
        total_duration=0
        for i, track in enumerate(tracks['items'], 1):
            if track:
                duration_min, duration_sec=divmod(track['duration_ms'] // 1000, 60)
                total_duration += track['duration_ms']
                print(f"{i:2d}. {track['name']} ({duration_min}:{duration_sec:02d})")
        
        #Display total album duration
        total_min, total_sec=divmod(total_duration // 1000, 60)
        total_hours=total_min // 60
        total_min=total_min % 60
        
        if total_hours > 0:
            print(f"\n⏱️  Total Album Duration: {total_hours}h {total_min}m {total_sec}s")
        else:
            print(f"\n⏱️  Total Album Duration: {total_min}m {total_sec}s")

def show_login_menu(api):
    """Show initial login menu"""
    print("\n🎵 SPOTIFY DASHBOARD")
    print("=" * 40)
    print("1. 🔑 Login to Spotify")
    print("2. ❌ Exit")
    
    while True:
        choice=input("\nSelect option (1-2): ").strip()
        if choice=='1':
            if api.authenticate():
                return True
            else:
                print("❌ Authentication failed")
                return False
        elif choice=='2':
            print("👋 Goodbye!")
            return False
        else:
            print("❌ Invalid choice. Please enter 1 or 2.")

def show_main_menu(api):
    """Show main menu after successful login"""
    while True:
        user_data=api.make_request("me")
        user_name=user_data.get('display_name', 'Unknown User') if "error" not in user_data else 'User'
        
        print(f"\n🎵 SPOTIFY DASHBOARD - MAIN MENU")
        print("=" * 50)
        print(f"Logged in as: {user_name}")
        print()
        print("1. 📚 Study Music Analytics & Recommendations")
        print("2. 📊 Show Your Data")
        print("3. 🇺🇸 Top Charts in US")
        print("4. 🌍 Global Top Charts")
        print("5. 🔍 Search Artist")
        print("6. 🎵 Search Song")
        print("7. 💿 Search Album")
        print("8. ❌ Exit")
        
        choice=input("\nSelect option (1-8): ").strip()
        
        if choice=='1':
            analyze_study_music(api)
        elif choice=='2':
            show_user_data(api)
        elif choice=='3':
            show_us_charts(api)
        elif choice=='4':
            show_global_charts(api)
        elif choice=='5':
            search_artist(api)
        elif choice=='6':
            search_song(api)
        elif choice=='7':
            search_album(api)
        elif choice=='8':
            print("👋 Thanks for using Spotify Dashboard!")
            return
        else:
            print("❌ Invalid choice. Please enter 1-8.")

def main():
    """Main application"""
    print("🎵 Welcome to Spotify Dashboard")
    print("=" * 40)
    
    api=SpotifyAPI()
    
    #Check if already authenticated
    if api.access_token:
        print("🔐 Found saved authentication token")
        test_request=api.make_request("me")
        
        if "error" not in test_request:
            print("✅ Successfully connected to Spotify!")
            show_main_menu(api)
            return
        else:
            print("🔄 Saved login is invalid. Please login again.")
    
    #Show login menu if not authenticated
    if show_login_menu(api):
        print("✅ Successfully connected to Spotify!")
        show_main_menu(api)

if __name__=="__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!")
    except Exception as e:
        print(f"❌ An error occurred: {e}")