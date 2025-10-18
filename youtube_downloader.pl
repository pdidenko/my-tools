#!/usr/bin/perl
use strict;
use warnings;
use utf8;
use LWP::UserAgent;
use HTTP::Request;
use File::Path qw(make_path);
use File::Basename;
use Time::HiRes qw(sleep);
use IO::Socket::SSL;
use JSON;

# Set UTF-8 encoding for output
binmode(STDOUT, ":utf8");

my $video_url = shift @ARGV;
my $format = shift @ARGV || 'best';  # best, mp4, webm, m4a, etc.

if (!$video_url || $video_url eq '--help' || $video_url eq '-h') {
    print_help();
    exit 0;
}

print "YouTube Downloader\n";
print "URL: $video_url\n";
print "Format: $format\n\n";

# Check if yt-dlp is installed
my $yt_dlp_path = check_yt_dlp();
unless ($yt_dlp_path) {
    print "yt-dlp is not installed on your system.\n";
    print "yt-dlp is required for reliable YouTube downloads.\n\n";
    print "To install yt-dlp:\n";
    print "1. Using Homebrew (recommended for macOS):\n";
    print "   brew install yt-dlp\n\n";
    print "2. Using pip (Python package manager):\n";
    print "   pip install yt-dlp\n";
    print "   or\n";
    print "   pip3 install yt-dlp\n\n";
    print "After installation, run this script again.\n";
    exit 1;
}

sub check_yt_dlp {
    # Check if yt-dlp is available in PATH
    if (system("which yt-dlp > /dev/null 2>&1") == 0) {
        return "yt-dlp";
    }

    # Try common installation paths
    my @paths = (
        "/usr/local/bin/yt-dlp",
        "/usr/bin/yt-dlp",
        "/opt/homebrew/bin/yt-dlp",
        "$ENV{HOME}/Library/Python/3.9/bin/yt-dlp",
        "$ENV{HOME}/Library/Python/3.10/bin/yt-dlp",
        "$ENV{HOME}/Library/Python/3.11/bin/yt-dlp",
        "$ENV{HOME}/Library/Python/3.12/bin/yt-dlp",
        "$ENV{HOME}/.local/bin/yt-dlp"
    );

    foreach my $path (@paths) {
        if (-x $path) {
            return $path;
        }
    }

    return undef;
}

sub print_help {
    print "YouTube Downloader - Download YouTube videos using yt-dlp\n\n";
    print "Usage:\n";
    print "  perl $0 <YouTube_URL> [format]\n";
    print "  perl $0 --help\n";
    print "  perl $0 -h\n\n";
    print "Arguments:\n";
    print "  <YouTube_URL>    The URL of the YouTube video to download\n";
    print "  [format]         Optional format specifier (default: best)\n\n";
    print "Available formats:\n";
    print "  best             Best available quality in MP4 (default)\n";
    print "  mp4              MP4 format\n";
    print "  webm             WebM format\n";
    print "  m4a              Audio only in M4A\n";
    print "  720p, 1080p, etc. Specific resolution\n\n";
    print "Examples:\n";
    print "  perl $0 \"https://www.youtube.com/watch?v=dQw4w9WgXcQ\"\n";
    print "  perl $0 \"https://www.youtube.com/watch?v=dQw4w9WgXcQ\" mp4\n";
    print "  perl $0 \"https://www.youtube.com/watch?v=dQw4w9WgXcQ\" 720p\n\n";
    print "Requirements:\n";
    print "  - yt-dlp must be installed (script will check and provide instructions if missing)\n";
    print "  - Perl modules: LWP::UserAgent, HTTP::Request, etc.\n\n";
    print "For more information, see README.md\n";
}

# Create user agent
my $ua = LWP::UserAgent->new(
    agent => 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    timeout => 30,
    ssl_opts => {
        verify_hostname => 0,
        SSL_verify_mode => IO::Socket::SSL::SSL_VERIFY_NONE,
    },
);

# Add comprehensive headers to mimic a real browser
$ua->default_header('Accept' => 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7');
$ua->default_header('Accept-Language' => 'en-US,en;q=0.9,ru;q=0.8');
$ua->default_header('Accept-Encoding' => 'gzip, deflate, br');
$ua->default_header('Cache-Control' => 'max-age=0');
$ua->default_header('DNT' => '1');
$ua->default_header('Connection' => 'keep-alive');
$ua->default_header('Upgrade-Insecure-Requests' => '1');
$ua->default_header('Sec-Fetch-Dest' => 'document');
$ua->default_header('Sec-Fetch-Mode' => 'navigate');
$ua->default_header('Sec-Fetch-Site' => 'none');
$ua->default_header('Sec-Fetch-User' => '?1');
$ua->default_header('Sec-Ch-Ua' => '"Google Chrome";v="119", "Chromium";v="119", "Not?A_Brand";v="24"');
$ua->default_header('Sec-Ch-Ua-Mobile' => '?0');
$ua->default_header('Sec-Ch-Ua-Platform' => '"macOS"');

print "Fetching video page...\n";

# Get video page
my $request = HTTP::Request->new(GET => $video_url);
my $response = $ua->request($request);

if (!$response->is_success) {
    die "Failed to fetch video page: " . $response->status_line . "\n";
}

my $html = $response->decoded_content;

# Extract video title
my $title = 'Unknown Title';
if ($html =~ m|<title>([^<]+)</title>|i) {
    $title = $1;
    $title =~ s/ - YouTube$//;  # Remove " - YouTube" suffix
    $title =~ s/[^\w\s\-]//g;   # Remove special characters
    $title =~ s/\s+/_/g;        # Replace spaces with underscores
}

print "Video title: $title\n";
binmode(STDOUT, ":utf8");

# Try to extract video info using yt-dlp (most reliable method)
print "Attempting download with yt-dlp...\n";

my $yt_dlp_cmd = $yt_dlp_path;

my $output_file = sanitize_filename("$title." . ($format eq 'best' ? 'mp4' : $format));
my $command = $yt_dlp_cmd;

# Build yt-dlp command based on format
if ($format eq 'best') {
    $command .= " -f 'best[ext=mp4]/best'";  # Prefer progressive MP4, fallback to any best
} elsif ($format eq 'mp4') {
    $command .= " -f 'best[ext=mp4]'";
} elsif ($format eq 'webm') {
    $command .= " -f 'best[ext=webm]'";
} elsif ($format eq 'm4a') {
    $command .= " -f 'bestaudio[ext=m4a]'";  # Audio only
} elsif ($format =~ /^\d+p$/) {  # Specific resolution like 720p
    my $height = $format =~ s/p$//r;
    $command .= " -f 'best[ext=mp4][height<=$height]/best[height<=$height]'";
}

$command .= " --no-playlist --no-warnings --restrict-filenames";
$command .= " --user-agent 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36'";
$command .= " --add-header 'Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7'";
$command .= " --add-header 'Accept-Language: en-US,en;q=0.9,ru;q=0.8'";
$command .= " --add-header 'Sec-Ch-Ua: \"Google Chrome\";v=\"119\", \"Chromium\";v=\"119\", \"Not?A_Brand\";v=\"24\"'";
$command .= " --add-header 'Sec-Ch-Ua-Mobile: ?0'";
$command .= " --add-header 'Sec-Ch-Ua-Platform: \"macOS\"'";
$command .= " --sleep-requests 3 --min-sleep-interval 3 --max-sleep-interval 8";  # More delays to avoid rate limiting
$command .= " --retries 50 --fragment-retries 20 --retry-sleep 10";  # More retries for network issues
$command .= " --geo-bypass --no-check-certificates";  # Handle geo-restrictions and SSL issues
$command .= " --socket-timeout 30 --concurrent-fragments 1";  # Reduce concurrent fragments to avoid timeouts
$command .= " -o '$output_file' '$video_url'";

print "Running: $command\n";

my $exit_code = system($command);

if ($exit_code == 0) {
    if (-f $output_file && -s $output_file) {
        print "Download completed successfully!\n";
        print "File: $output_file (" . (-s $output_file) . " bytes)\n";
    } else {
        print "Download failed: output file not found or empty\n";
        exit 1;
    }
} else {
    print "yt-dlp failed (exit code: $exit_code)\n";
    print "Trying alternative method...\n";

    # Fallback: try to extract direct video URL (less reliable)
    alternative_download($html, $title, $format);
}

sub alternative_download {
    my ($html, $title, $format) = @_;

    print "Attempting alternative download method...\n";

    # This is a simplified fallback - in reality, YouTube changes their format frequently
    # For production use, yt-dlp is strongly recommended

    print "Alternative method not fully implemented.\n";
    print "Please install yt-dlp for reliable YouTube downloads:\n";
    print "  pip install yt-dlp\n";
    print "Or use: brew install yt-dlp\n";

    exit 1;
}

sub sanitize_filename {
    my ($name) = @_;
    $name =~ s/[^\w\.-]/_/g;
    return $name;
}

print "\nDone.\n";
