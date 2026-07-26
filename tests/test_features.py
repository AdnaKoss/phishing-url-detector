from features.extractor import FEATURE_ORDER, URLFeatureExtractor


def make_extractor():
    # fetch_remote=False keeps unit tests fast/offline and deterministic;
    # network-dependent behaviour is covered separately where noted.
    return URLFeatureExtractor(timeout=3.0, fetch_remote=False)


def test_feature_order_has_30_entries():
    assert len(FEATURE_ORDER) == 30
    assert len(set(FEATURE_ORDER)) == 30  # no duplicates


def test_extract_returns_all_features_as_ints():
    ex = make_extractor()
    result = ex.extract("http://example.com")
    assert set(result.features.keys()) == set(FEATURE_ORDER)
    for name, value in result.features.items():
        assert isinstance(value, int), f"{name} should be int, got {type(value)}"
        assert value in (-1, 0, 1), f"{name} has out-of-range value {value}"


def test_having_ip_address_flags_ip_literal_host():
    ex = make_extractor()
    ip_result = ex.extract("http://192.168.0.1/login")
    domain_result = ex.extract("http://example.com/login")
    assert ip_result.features["having_IP_Address"] == -1
    assert domain_result.features["having_IP_Address"] == 1


def test_having_at_symbol_detected():
    ex = make_extractor()
    result = ex.extract("http://example.com@evil.test/path")
    assert result.features["having_At_Symbol"] == -1


def test_shortening_service_detected():
    ex = make_extractor()
    result = ex.extract("http://bit.ly/abc123")
    assert result.features["Shortining_Service"] == -1


def test_prefix_suffix_hyphen_in_domain():
    ex = make_extractor()
    result = ex.extract("http://paypal-secure-login.com")
    assert result.features["Prefix_Suffix"] == -1


def test_url_length_thresholds():
    ex = make_extractor()
    short_url = "http://example.com"
    long_url = "http://example.com/" + ("a" * 80)
    assert ex.extract(short_url).features["URL_Length"] == 1
    assert ex.extract(long_url).features["URL_Length"] == -1


def test_having_sub_domain_counts_labels():
    ex = make_extractor()
    no_sub = ex.extract("http://example.com")
    one_sub = ex.extract("http://mail.example.com")
    many_sub = ex.extract("http://a.b.c.example.com")
    assert no_sub.features["having_Sub_Domain"] == 1
    assert one_sub.features["having_Sub_Domain"] == 0
    assert many_sub.features["having_Sub_Domain"] == -1


def test_https_token_trick_in_hostname():
    ex = make_extractor()
    result = ex.extract("http://https-paypal-login.com")
    assert result.features["HTTPS_token"] == -1


def test_url_without_scheme_gets_one_added():
    ex = make_extractor()
    result = ex.extract("example.com")
    assert result.url.startswith("http://")


def test_offline_mode_defaults_html_features_to_legitimate():
    # With fetch_remote=False, HTML/JS-derived features should fall back to
    # their "no evidence of phishing" default rather than raising.
    ex = make_extractor()
    result = ex.extract("http://example.com")
    for name in ("Favicon", "Request_URL", "URL_of_Anchor", "SFH", "Iframe"):
        assert result.features[name] == 1
