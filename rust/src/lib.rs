#![forbid(unsafe_code)]

//! Pure Safe Rust pre-scan engine for WBCSD PACT Pathfinder v3.0 (PCF) Gate.
//! Zero unsafe code, zero FFI, communicates via persistent `--worker` JSON-line stdio IPC.

use std::collections::BTreeMap;
use std::fmt::Write as _;

/// Validate an RFC 4122 UUIDv4 string.
pub fn is_valid_uuid_v4(raw: &str) -> bool {
    let s = raw.trim().as_bytes();
    if s.len() != 36 {
        return false;
    }
    for (idx, &b) in s.iter().enumerate() {
        match idx {
            8 | 13 | 18 | 23 => {
                if b != b'-' {
                    return false;
                }
            }
            14 => {
                if b != b'4' {
                    return false;
                }
            }
            19 => {
                if !matches!(b, b'8' | b'9' | b'a' | b'b' | b'A' | b'B') {
                    return false;
                }
            }
            _ => {
                if !b.is_ascii_hexdigit() {
                    return false;
                }
            }
        }
    }
    true
}

/// Minimal, zero-dependency JSON value representation for worker IPC.
#[derive(Debug, Clone, PartialEq)]
pub enum JsonVal {
    Null,
    Bool(bool),
    Num(f64),
    Str(String),
    Arr(Vec<JsonVal>),
    Obj(BTreeMap<String, JsonVal>),
}

impl JsonVal {
    pub fn as_str(&self) -> Option<&str> {
        match self {
            JsonVal::Str(s) => Some(s.as_str()),
            _ => None,
        }
    }

    pub fn as_f64(&self) -> Option<f64> {
        match self {
            JsonVal::Num(n) => Some(*n),
            _ => None,
        }
    }

    pub fn as_arr(&self) -> Option<&[JsonVal]> {
        match self {
            JsonVal::Arr(a) => Some(a.as_slice()),
            _ => None,
        }
    }

    pub fn as_obj(&self) -> Option<&BTreeMap<String, JsonVal>> {
        match self {
            JsonVal::Obj(o) => Some(o),
            _ => None,
        }
    }
}

struct Parser<'a> {
    bytes: &'a [u8],
    pos: usize,
}

impl<'a> Parser<'a> {
    fn new(input: &'a str) -> Self {
        Self {
            bytes: input.as_bytes(),
            pos: 0,
        }
    }

    fn skip_ws(&mut self) {
        while self.pos < self.bytes.len() && self.bytes[self.pos].is_ascii_whitespace() {
            self.pos += 1;
        }
    }

    fn parse_value(&mut self) -> Result<JsonVal, String> {
        self.skip_ws();
        if self.pos >= self.bytes.len() {
            return Err("unexpected EOF".to_string());
        }
        match self.bytes[self.pos] {
            b'{' => self.parse_obj(),
            b'[' => self.parse_arr(),
            b'"' => self.parse_str().map(JsonVal::Str),
            b't' => self.expect_lit(b"true", JsonVal::Bool(true)),
            b'f' => self.expect_lit(b"false", JsonVal::Bool(false)),
            b'n' => self.expect_lit(b"null", JsonVal::Null),
            b'-' | b'0'..=b'9' => self.parse_num(),
            other => Err(format!("unexpected byte: {}", other as char)),
        }
    }

    fn expect_lit(&mut self, lit: &[u8], val: JsonVal) -> Result<JsonVal, String> {
        if self.bytes[self.pos..].starts_with(lit) {
            self.pos += lit.len();
            Ok(val)
        } else {
            Err("invalid literal".to_string())
        }
    }

    fn parse_str(&mut self) -> Result<String, String> {
        self.pos += 1; // skip opening quote
        let mut out = String::new();
        while self.pos < self.bytes.len() {
            let b = self.bytes[self.pos];
            self.pos += 1;
            if b == b'"' {
                return Ok(out);
            }
            if b == b'\\' {
                if self.pos >= self.bytes.len() {
                    return Err("unterminated escape".to_string());
                }
                let esc = self.bytes[self.pos];
                self.pos += 1;
                match esc {
                    b'"' => out.push('"'),
                    b'\\' => out.push('\\'),
                    b'/' => out.push('/'),
                    b'b' => out.push('\u{0008}'),
                    b'f' => out.push('\u{000C}'),
                    b'n' => out.push('\n'),
                    b'r' => out.push('\r'),
                    b't' => out.push('\t'),
                    b'u' => {
                        if self.pos + 4 > self.bytes.len() {
                            return Err("short unicode escape".to_string());
                        }
                        let hex = std::str::from_utf8(&self.bytes[self.pos..self.pos + 4])
                            .map_err(|_| "invalid utf8".to_string())?;
                        let code = u32::from_str_radix(hex, 16)
                            .map_err(|_| "invalid hex escape".to_string())?;
                        self.pos += 4;
                        if let Some(ch) = char::from_u32(code) {
                            out.push(ch);
                        }
                    }
                    _ => return Err("unsupported escape".to_string()),
                }
            } else if b < 0x80 {
                out.push(b as char);
            } else {
                let start = self.pos - 1;
                while self.pos < self.bytes.len() && (self.bytes[self.pos] & 0xC0) == 0x80 {
                    self.pos += 1;
                }
                let slice = std::str::from_utf8(&self.bytes[start..self.pos])
                    .map_err(|_| "invalid utf8".to_string())?;
                out.push_str(slice);
            }
        }
        Err("unterminated string".to_string())
    }

    fn parse_num(&mut self) -> Result<JsonVal, String> {
        let start = self.pos;
        while self.pos < self.bytes.len() {
            let b = self.bytes[self.pos];
            if matches!(b, b'0'..=b'9' | b'-' | b'+' | b'.' | b'e' | b'E') {
                self.pos += 1;
            } else {
                break;
            }
        }
        let s = std::str::from_utf8(&self.bytes[start..self.pos])
            .map_err(|_| "invalid number".to_string())?;
        let n: f64 = s.parse().map_err(|_| "invalid float".to_string())?;
        Ok(JsonVal::Num(n))
    }

    fn parse_arr(&mut self) -> Result<JsonVal, String> {
        self.pos += 1; // '['
        let mut items = Vec::new();
        self.skip_ws();
        if self.pos < self.bytes.len() && self.bytes[self.pos] == b']' {
            self.pos += 1;
            return Ok(JsonVal::Arr(items));
        }
        loop {
            items.push(self.parse_value()?);
            self.skip_ws();
            if self.pos >= self.bytes.len() {
                return Err("unterminated array".to_string());
            }
            match self.bytes[self.pos] {
                b',' => self.pos += 1,
                b']' => {
                    self.pos += 1;
                    return Ok(JsonVal::Arr(items));
                }
                _ => return Err("expected ',' or ']'".to_string()),
            }
        }
    }

    fn parse_obj(&mut self) -> Result<JsonVal, String> {
        self.pos += 1; // '{'
        let mut map = BTreeMap::new();
        self.skip_ws();
        if self.pos < self.bytes.len() && self.bytes[self.pos] == b'}' {
            self.pos += 1;
            return Ok(JsonVal::Obj(map));
        }
        loop {
            self.skip_ws();
            if self.pos >= self.bytes.len() || self.bytes[self.pos] != b'"' {
                return Err("expected string key".to_string());
            }
            let key = self.parse_str()?;
            self.skip_ws();
            if self.pos >= self.bytes.len() || self.bytes[self.pos] != b':' {
                return Err("expected ':'".to_string());
            }
            self.pos += 1;
            let val = self.parse_value()?;
            map.insert(key, val);
            self.skip_ws();
            if self.pos >= self.bytes.len() {
                return Err("unterminated object".to_string());
            }
            match self.bytes[self.pos] {
                b',' => self.pos += 1,
                b'}' => {
                    self.pos += 1;
                    return Ok(JsonVal::Obj(map));
                }
                _ => return Err("expected ',' or '}'".to_string()),
            }
        }
    }
}

/// Parse a JSON string into JsonVal.
pub fn parse_json(input: &str) -> Result<JsonVal, String> {
    let mut p = Parser::new(input);
    let val = p.parse_value()?;
    p.skip_ws();
    if p.pos != p.bytes.len() {
        return Err("trailing characters".to_string());
    }
    Ok(val)
}

/// Process a single JSON-line worker request and return a JSON-line response.
pub fn process_worker_line(line: &str) -> String {
    let parsed = match parse_json(line) {
        Ok(v) => v,
        Err(e) => {
            return format!("{{\"ok\":false,\"error\":\"{}\"}}", escape_json(&e));
        }
    };
    let Some(obj) = parsed.as_obj() else {
        return "{\"ok\":false,\"error\":\"expected object\"}".to_string();
    };
    let req_id = obj
        .get("id")
        .and_then(|v| v.as_f64())
        .map(|n| n as i64)
        .unwrap_or(0);
    let method = obj.get("method").and_then(|v| v.as_str()).unwrap_or("");
    let params = obj.get("params").and_then(|v| v.as_obj());

    match method {
        "ping" => format!(
            "{{\"id\":{req_id},\"ok\":true,\"result\":{{\"engine\":\"rust-safe-worker\",\"status\":\"ok\"}}}}"
        ),
        "prescan_footprints" => {
            let fps = params
                .and_then(|p| p.get("footprints"))
                .and_then(|v| v.as_arr())
                .unwrap_or(&[]);
            let mut items_json = String::from("[");
            for (idx, item) in fps.iter().enumerate() {
                if idx > 0 {
                    items_json.push(',');
                }
                let fp_obj = item.as_obj();
                let id_str = fp_obj
                    .and_then(|m| m.get("id"))
                    .and_then(|v| v.as_str())
                    .unwrap_or("");
                let spec_str = fp_obj
                    .and_then(|m| m.get("specVersion"))
                    .and_then(|v| v.as_str())
                    .unwrap_or("");
                let amount_pos = fp_obj
                    .and_then(|m| m.get("unitaryProductAmount"))
                    .and_then(|v| v.as_f64())
                    .is_some_and(|n| n.is_finite() && n > 0.0);

                let uuid_ok = is_valid_uuid_v4(id_str);
                let is_v3 = spec_str == "3.0.0";
                let is_v2_dep = spec_str.starts_with("2.");

                let _ = write!(
                    items_json,
                    "{{\"index\":{idx},\"uuid_v4_valid\":{uuid_ok},\"is_v3\":{is_v3},\"is_v2_deprecated\":{is_v2_dep},\"unitary_amount_positive\":{amount_pos}}}"
                );
            }
            items_json.push(']');
            format!(
                "{{\"id\":{req_id},\"ok\":true,\"result\":{{\"engine\":\"rust-safe-worker\",\"count\":{},\"items\":{items_json}}}}}",
                fps.len()
            )
        }
        other => format!(
            "{{\"id\":{req_id},\"ok\":false,\"error\":\"unknown method: {}\"}}",
            escape_json(other)
        ),
    }
}

fn escape_json(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c => out.push(c),
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_uuid_v4_validation() {
        assert!(is_valid_uuid_v4("550e8400-e29b-41d4-a716-446655440000"));
        assert!(!is_valid_uuid_v4("550e8400-e29b-11d4-a716-446655440000")); // v1, not v4
        assert!(!is_valid_uuid_v4("not-a-uuid"));
    }

    #[test]
    fn test_worker_ping_and_prescan() {
        let ping_resp = process_worker_line(r#"{"id":1,"method":"ping","params":{}}"#);
        assert!(ping_resp.contains("\"rust-safe-worker\""));
        assert!(ping_resp.contains("\"ok\":true"));

        let scan_resp = process_worker_line(
            r#"{"id":2,"method":"prescan_footprints","params":{"footprints":[{"id":"550e8400-e29b-41d4-a716-446655440000","specVersion":"3.0.0","unitaryProductAmount":1.5},{"id":"bad","specVersion":"2.1.0","unitaryProductAmount":0}]}}"#,
        );
        assert!(scan_resp.contains("\"count\":2"));
        assert!(scan_resp.contains("\"uuid_v4_valid\":true"));
        assert!(scan_resp.contains("\"is_v2_deprecated\":true"));
    }
}
