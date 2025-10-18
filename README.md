# My Tools

A collection of useful scripts and tools.

## YouTube Downloader

A Perl script for downloading YouTube videos using yt-dlp.

### Features

- Downloads videos in various formats (best, mp4, webm, m4a, specific resolutions)
- Checks for yt-dlp installation and provides installation instructions if not found
- Handles YouTube's restrictions and SSL issues
- Supports retries and geo-bypass

### Requirements

- Perl 5
- yt-dlp (will be checked and installation instructions provided if missing)
- Required Perl modules: LWP::UserAgent, HTTP::Request, File::Path, File::Basename, Time::HiRes, IO::Socket::SSL, JSON

### Usage

```bash
perl youtube_downloader.pl <YouTube_URL> [format]
```

Formats:
- `best` (default): Best available quality in MP4
- `mp4`: MP4 format
- `webm`: WebM format
- `m4a`: Audio only in M4A
- `720p`, `1080p`, etc.: Specific resolution

### Installation

1. Install yt-dlp:
   - macOS: `brew install yt-dlp`
   - Or: `pip install yt-dlp`

2. Install required Perl modules (if not already installed):
   ```bash
   cpan LWP::UserAgent HTTP::Request File::Path File::Basename Time::HiRes IO::Socket::SSL JSON
   ```

### Example

```bash
perl youtube_downloader.pl "https://www.youtube.com/watch?v=dQw4w9WgXcQ" best
```

This will download the video in the best available MP4 quality.
